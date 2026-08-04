"""LLMチャットページ.

TODO: 以下を実装してください。
  1. Ollama API の tool calling を使って LLM とチャット
  2. LLM が必要に応じて MCP Server のツールを呼び出せるようにする
  3. チャット履歴を st.session_state で管理
"""

import asyncio
import httpx
import streamlit as st
import os
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

# ── 設定 ──────────────────────────────────────────────────
OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    f"http://{os.getenv('OLLAMA_HOST', 'ollama')}:{os.getenv('OLLAMA_PORT', '11434')}",
)
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
MCP_BASE_URL = os.getenv("MCP_BASE_URL", "http://mcp-server:8001")
MCP_URL = f"{MCP_BASE_URL}/mcp/"

st.header("CO2 データ分析チャット")

# ── セッション初期化 ──────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []

SYSTEM_PROMPT = (
    "あなたは室内環境とCO2濃度の専門家AIアシスタントです。"
    "提供されたツールを使用して最新のCO2データを取得し、具体的な数値に基づいて分析やアドバイスを行ってください。"
    "回答は日本語で、親しみやすく簡潔にまとめてください。"
)

# ── ツール定義 (Ollama 用) ──────────────────────────────
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_latest_co2",
            "description": "最新のCO2測定値を取得する",
            "parameters": {
                "type": "object",
                "properties": {
                    "limit": {"type": "integer", "description": "取得件数 (1-100)"}
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_co2_stats",
            "description": "CO2測定値の統計情報（平均・最小・最大など）を取得する",
            "parameters": {
                "type": "object",
                "properties": {
                    "since": {"type": "string", "description": "開始日時 (ISO 8601)"},
                    "until": {"type": "string", "description": "終了日時 (ISO 8601)"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_co2_level",
            "description": "現在のCO2レベルが閾値を超えているか判定する",
            "parameters": {
                "type": "object",
                "properties": {
                    "threshold": {"type": "number", "description": "判定しきい値(ppm)"}
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_co2_trend",
            "description": "直近N分間のCO2推移（上昇・下降・安定）を分析する",
            "parameters": {
                "type": "object",
                "properties": {
                    "minutes": {"type": "integer", "description": "分析対象の期間(分)"}
                },
            },
        },
    },
]

# ── MCP ツール呼び出しヘルパー ────────────────────────────
async def _call_mcp_tool(name: str, arguments: dict) -> str:
    """MCP Server に接続してツールを呼び出す非同期関数。"""
    async with streamablehttp_client(MCP_URL) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(name, arguments)
            return result.content[0].text

def call_mcp_tool(name: str, arguments: dict) -> str:
    """MCP ツールを同期的に呼び出すためのラッパー。"""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(_call_mcp_tool(name, arguments))
    finally:
        loop.close()

# ── チャット履歴の表示 ────────────────────────────────────
for msg in st.session_state.messages:
    # ツール実行結果などは画面に出さないように role が user/assistant のものだけ表示
    if msg["role"] in ["user", "assistant"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

# ── メイン処理 ────────────────────────────────────────────
if prompt := st.chat_input("現在のCO2濃度はどうですか？"):
    # ユーザーメッセージの表示
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("データを分析中..."):
            try:
                # 送信用メッセージ構築
                api_messages = [{"role": "system", "content": SYSTEM_PROMPT}]
                api_messages.extend(st.session_state.messages)

                # 1. LLM にツール定義付きで問い合わせ
                resp = httpx.post(
                    f"{OLLAMA_BASE_URL}/api/chat",
                    json={
                        "model": OLLAMA_MODEL,
                        "messages": api_messages,
                        "tools": TOOLS,
                        "stream": False,
                    },
                    timeout=120,
                )
                resp.raise_for_status()
                res_json = resp.json()
                msg = res_json["message"]

                # 2. ツール呼び出し（Tool Calls）があるか確認
                if msg.get("tool_calls"):
                    api_messages.append(msg) # LLMのツール呼び出し指示を履歴に追加
                    
                    for tool_call in msg["tool_calls"]:
                        t_name = tool_call["function"]["name"]
                        t_args = tool_call["function"]["arguments"]
                        
                        st.caption(f"🛠️ ツール実行中: {t_name}")
                        
                        # 実際のツール実行 (MCP Server 経由)
                        tool_result = call_mcp_tool(t_name, t_args)
                        
                        # ツールの実行結果を履歴に追加
                        api_messages.append({
                            "role": "tool",
                            "content": tool_result,
                        })

                    # 3. ツール結果を含めて LLM に再送し、最終回答を得る
                    final_resp = httpx.post(
                        f"{OLLAMA_BASE_URL}/api/chat",
                        json={
                            "model": OLLAMA_MODEL,
                            "messages": api_messages,
                            "stream": False,
                        },
                        timeout=120,
                    )
                    final_resp.raise_for_status()
                    answer = final_resp.json()["message"]["content"]
                else:
                    # ツール呼び出しが必要なかった場合
                    answer = msg.get("content", "")

            except Exception as e:
                answer = f"申し訳ありません、エラーが発生しました: {e}"

        st.markdown(answer)
        st.session_state.messages.append({"role": "assistant", "content": answer})

# ── サイドバー ────────────────────────────────────────────
with st.sidebar:
    st.subheader("チャット設定")
    if st.button("会話履歴をクリア"):
        st.session_state.messages = []
        st.rerun()
    
    st.divider()
    st.info(f"使用中のモデル: `{OLLAMA_MODEL}`")