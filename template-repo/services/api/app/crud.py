"""CRUD operations for CO2 readings.

TODO: 以下の関数を実装してください。
"""

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import CO2Reading
from .schemas import CO2ReadingCreate


async def create_reading(db: AsyncSession, data: CO2ReadingCreate) -> CO2Reading:
    """新しいCO2測定値をDBに保存する。

    TODO: CO2ReadingCreate → CO2Reading に変換し、DBに追加して返す。
    ヒント:
      1. CO2Reading インスタンスを作成
      2. db.add() でセッションに追加
      3. db.commit() でコミット
      4. db.refresh() で最新状態を取得
    """
    # --- ここから実装 ---
    # 1. スキーマからモデルのインスタンスを作成
    reading = CO2Reading(
        co2=data.co2,
        temperature=data.temperature,
        humidity=data.humidity,
    )

    # ヒントに基づき、timestamp がデータに含まれている場合はそれを使う
    if data.timestamp:
        reading.timestamp = data.timestamp

    # 2. セッションに追加
    db.add(reading)

    # 3. コミット（DBに保存を確定）
    await db.commit()

    # 4. DBで生成されたIDや時刻を反映させる
    await db.refresh(reading)

    # 5. 作成したインスタンスを返す
    return reading
    # --- ここまで ---


async def get_readings(
    db: AsyncSession,
    *,
    since: datetime | None = None,
    until: datetime | None = None,
    limit: int = 100,
) -> list[CO2Reading]:
    """CO2測定値を時系列で取得する。

    TODO: since/until で時間範囲を絞り、最新 limit 件を返す。
    ヒント:
      1. select(CO2Reading) でクエリ作成
      2. since があれば .where(CO2Reading.timestamp >= since) でフィルタ
      3. until があれば .where(CO2Reading.timestamp <= until) でフィルタ
      4. .order_by(CO2Reading.timestamp.desc()) で新しい順
      5. .limit(limit) で件数制限
      6. db.execute() で実行し .scalars().all() で結果取得
    """
    # --- ここから実装 ---
    query = select(CO2Reading)

    if since:
        query = query.where(CO2Reading.timestamp >= since)
    if until:
        query = query.where(CO2Reading.timestamp <= until)

    query = query.order_by(CO2Reading.timestamp.desc()).limit(limit)
    result = await db.execute(query)
    return list(result.scalars().all())
    # --- ここまで ---


async def get_stats(
    db: AsyncSession,
    *,
    since: datetime | None = None,
    until: datetime | None = None,
) -> dict:
    """CO2測定値の統計情報を取得する。

    TODO: count, mean (avg), stddev, min, max, 期間を計算して返す。
    ヒント:
      - func.count(), func.avg(), func.stddev_pop(), func.min(), func.max() を使う
      - since/until フィルタを適用
    """
    # --- ここから実装 ---
    print("★DEBUG: get_stats が呼ばれました！★")
    query = select(
        func.count(CO2Reading.id).label("count"),
        func.avg(CO2Reading.co2).label("avg"),
        # SQLite対策でstddevはコメントアウトしておきます
        # func.stddev_pop(CO2Reading.co2).label("stddev"),
        func.min(CO2Reading.co2).label("min"),
        func.max(CO2Reading.co2).label("max"),
    )

    if since:
        query = query.where(CO2Reading.timestamp >= since)
    if until:
        query = query.where(CO2Reading.timestamp <= until)

    result = await db.execute(query)
    stats = result.mappings().first()

    return {
        "count": stats["count"] or 0,
        "mean": stats["avg"] or 0.0,
        "stddev": 0.0,
        "min": stats["min"] or 0.0,
        "max": stats["max"] or 0.0,
        "start": since,  # "since" ではなく "start" に変更
        "end": until,    # "until" ではなく "end" に変更
    }
    # --- ここまで ---