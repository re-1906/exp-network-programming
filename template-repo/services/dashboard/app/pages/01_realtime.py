"""リアルタイムCO2グラフページ.

TODO: 以下を実装してください。
  1. APIから最新のCO2データを取得
  2. Plotlyでリアルタイムグラフを描画
  3. st.metric で現在値・統計値を表示
  4. 自動更新 (st.rerun + time.sleep)
"""

import time
import os
import httpx
import pandas as pd
import plotly.express as px
import streamlit as st

# 環境変数から API のベース URL を取得（デフォルトは Docker 内の api:8000）
API_BASE_URL = os.getenv("API_BASE_URL", "http://api:8000")

st.set_page_config(page_title="CO2 Monitor", layout="wide")
st.header("リアルタイム CO2 モニター")

# ── サイドバー設定 ──────────────────────────────────────────
st.sidebar.header("表示設定")
refresh = st.sidebar.number_input("更新間隔 (秒)", value=30, min_value=5, max_value=120)
limit = st.sidebar.number_input("取得件数", value=100, min_value=10, max_value=500)

# ── データ取得 ────────────────────────────────────────────
try:
    # API から最新データを取得
    resp = httpx.get(f"{API_BASE_URL}/co2/", params={"limit": limit}, timeout=10)
    resp.raise_for_status()
    data = resp.json()
except Exception as e:
    st.error(f"API接続エラー: {e}")
    st.info("API サーバーが起動しているか確認してください。")
    st.stop()

# データが空の場合の処理
if not data:
    st.warning("データがありません。センサからのデータを待っています...")
    time.sleep(5)
    st.rerun()

# ── データ変換 (Pandas DataFrame) ─────────────────────────
df = pd.DataFrame(data)
# タイムスタンプを datetime 型に変換し、時系列順に並べ替え
df["timestamp"] = pd.to_datetime(df["timestamp"])
df = df.sort_values("timestamp")

# ── 現在値の表示 (Metrics) ──────────────────────────────────
latest = df.iloc[-1]  # 最新の1行を取得

col1, col2, col3 = st.columns(3)
with col1:
    st.metric("CO2 濃度", f"{latest['co2']:.0f} ppm")
with col2:
    temp = latest.get('temperature')
    st.metric("温度", f"{temp:.1f} ℃" if temp is not None else "N/A")
with col3:
    hum = latest.get('humidity')
    st.metric("湿度", f"{hum:.1f} %" if hum is not None else "N/A")

# ── メイングラフ (Plotly) ──────────────────────────────────
fig = px.line(
    df, 
    x="timestamp", 
    y="co2", 
    title="CO2 濃度の推移",
    labels={"timestamp": "時刻", "co2": "CO2 (ppm)"},
    template="plotly_dark"  # 見やすいダークテーマ
)

# 1000ppm の閾値ラインを追加
fig.add_hline(y=1000, line_dash="dash", line_color="red", annotation_text="換気推奨 (1000ppm)")

st.plotly_chart(fig, use_container_width=True)

# ── 詳細データ表示 ──────────────────────────────────────────
with st.expander("温度・湿度の推移グラフ"):
    fig_sub = px.line(
        df, 
        x="timestamp", 
        y=["temperature", "humidity"],
        title="環境データの推移",
        labels={"timestamp": "時刻", "value": "値"}
    )
    st.plotly_chart(fig_sub, use_container_width=True)

with st.expander("生データ表を表示"):
    st.dataframe(df.sort_values("timestamp", ascending=False))

# ── 自動更新 ──────────────────────────────────────────────
# 指定した秒数待機してからページを再実行
st.empty() # 描画を整えるための空要素
time.sleep(refresh)
st.rerun()