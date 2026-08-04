"""MCP Tools for CO2 sensor data.

TODO: 4つのツールを実装してください。
各ツールは FastAPI (http://api:8000) を呼び出してデータを取得します。
"""

import httpx
from mcp.server.fastmcp import FastMCP

from .config import API_BASE_URL

mcp = FastMCP("CO2 Sensor MCP Server")


@mcp.tool()
async def get_latest_co2(limit: int = 10) -> str:
    """最新のCO2測定値を取得する。

    TODO: GET /co2/?limit={limit} を呼び出し、結果を文字列で返す。
    ヒント:
      - httpx.AsyncClient() を使って API にリクエスト
      - response.json() で結果をパース
      - 人間が読みやすい形式で文字列として返す
    """
    # --- ここから実装 ---
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{API_BASE_URL}/co2/", params={"limit": limit})
        resp.raise_for_status()
        readings = resp.json()

    if not readings:
        return "データがありません。"

    lines = []
    for r in readings:
        # 読みやすくフォーマット
        lines.append(f"  {r['timestamp']}: CO2={r['co2']}ppm, "
                     f"温度={r.get('temperature', 'N/A')}℃, "
                     f"湿度={r.get('humidity', 'N/A')}%")
    
    return f"最新{len(readings)}件のCO2測定値:\n" + "\n".join(lines)
    # --- ここまで ---


@mcp.tool()
async def get_co2_stats(since: str | None = None, until: str | None = None) -> str:
    """CO2測定値の統計情報（平均・標準偏差・最小・最大）を取得する。

    TODO: GET /co2/stats にクエリパラメータを付けて呼び出す。
    ヒント:
      - params dict を作り、since/until が None でないものだけ含める
      - 統計値を読みやすくフォーマットして返す
    """
    # --- ここから実装 ---
    params = {}
    if since:
        params["since"] = since
    if until:
        params["until"] = until

    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{API_BASE_URL}/co2/stats", params=params)
        resp.raise_for_status()
        stats = resp.json()

    return (
        f"CO2統計情報:\n"
        f"  件数: {stats['count']}\n"
        f"  平均: {stats['mean']:.1f}ppm\n"
        f"  標準偏差: {stats['stddev']:.1f}ppm\n"
        f"  最小: {stats['min']:.1f}ppm\n"
        f"  最大: {stats['max']:.1f}ppm\n"
        f"  期間: {stats['start']} ~ {stats['end']}"
    )
    # --- ここまで ---


@mcp.tool()
async def check_co2_level(threshold: float = 1000.0) -> str:
    """現在のCO2レベルが閾値を超えているか判定する。

    TODO:
      1. get_latest_co2(limit=1) 相当のAPIコールで最新値を取得
      2. CO2値が threshold を超えていれば警告メッセージ
      3. 超えていなければ正常メッセージを返す
    """
    # --- ここから実装 ---
    async with httpx.AsyncClient() as client:
        # 最新の1件を取得
        resp = await client.get(f"{API_BASE_URL}/co2/", params={"limit": 1})
        resp.raise_for_status()
        readings = resp.json()

    if not readings:
        return "データがありません。"

    latest = readings[0]
    co2 = latest["co2"]

    if co2 > threshold:
        return f"[警告] 現在のCO2濃度は {co2}ppm です。閾値 {threshold}ppm を超えています! 換気を推奨します。"
    else:
        return f"[正常] 現在のCO2濃度は {co2}ppm です (閾値: {threshold}ppm)。"
    # --- ここまで ---


@mcp.tool()
async def get_co2_trend(minutes: int = 60) -> str:
    """直近N分間のCO2トレンド（上昇・下降・安定）を分析する。

    TODO:
      1. since パラメータを計算して GET /co2/ を呼び出す
      2. 取得データの前半と後半の平均を比較
      3. トレンド（上昇↑ / 下降↓ / 安定→）を判定して返す
    """
    # --- ここから実装 ---
    # 指定された分前からのデータを取得するための時刻計算
    since_time = (datetime.now(timezone.utc) - timedelta(minutes=minutes)).isoformat()

    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{API_BASE_URL}/co2/", params={"since": since_time, "limit": 1000}
        )
        resp.raise_for_status()
        readings = resp.json()

    if len(readings) < 2:
        return f"直近{minutes}分のデータが不足しているためトレンドを分析できません ({len(readings)}件)。"

    # APIは新しい順に返すので、計算のために古い順（時系列順）に並べ替え
    readings.reverse()
    
    # データを半分に分けて平均を比較
    mid = len(readings) // 2
    first_half_avg = sum(r["co2"] for r in readings[:mid]) / mid
    second_half_avg = sum(r["co2"] for r in readings[mid:]) / (len(readings) - mid)
    diff = second_half_avg - first_half_avg

    # 変化量に基づきトレンド判定
    if diff > 20:
        trend = "上昇傾向 ↗️"
    elif diff < -20:
        trend = "下降傾向 ↘️"
    else:
        trend = "安定 ➡️"

    return (
        f"直近{minutes}分のCO2トレンド: {trend}\n"
        f"  前半平均: {first_half_avg:.1f}ppm\n"
        f"  後半平均: {second_half_avg:.1f}ppm\n"
        f"  変化量: {diff:+.1f}ppm\n"
        f"  分析データ数: {len(readings)}件"
    )
    # --- ここまで ---
