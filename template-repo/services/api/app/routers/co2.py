"""CO2 readings API router.

TODO: 各エンドポイントのレスポンスを実装してください。
"""

from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ..crud import create_reading, get_readings, get_stats
from ..database import get_db
from ..schemas import CO2ReadingCreate, CO2ReadingResponse, CO2Stats

router = APIRouter(prefix="/co2", tags=["CO2"])


@router.post("/", response_model=CO2ReadingResponse, status_code=201)
async def post_reading(
    data: CO2ReadingCreate,
    db: AsyncSession = Depends(get_db),
):
    """新しいCO2測定値を登録する。

    TODO: create_reading を呼び出して結果を返す。
    """
    # --- ここから実装 ---
    # 先ほど作成した crud の create_reading 関数を呼び出す
    reading = await create_reading(db, data)
    
    # 保存されたデータをそのまま返す
    return reading
    # --- ここまで ---


@router.get("/", response_model=list[CO2ReadingResponse])
async def list_readings(
    since: datetime | None = Query(None, description="開始日時 (ISO 8601)"),
    until: datetime | None = Query(None, description="終了日時 (ISO 8601)"),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
):
    """CO2測定値を取得する（新しい順）。

    TODO: get_readings を呼び出して結果を返す。
    """
    # --- ここから実装 ---
    # crud.py で作った get_readings 関数を呼び出す
    readings = await get_readings(
        db, 
        since=since, 
        until=until, 
        limit=limit
    )
    
    # 取得したリストをそのまま返す
    return readings
    # --- ここまで ---


@router.get("/stats", response_model=CO2Stats)
async def reading_stats(
    since: datetime | None = Query(None),
    until: datetime | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """CO2測定値の統計情報を取得する。

    TODO: get_stats を呼び出して結果を返す。
    """
    # --- ここから実装 ---
    # 1. crud.py で作成した get_stats 関数を呼び出す
    stats = await get_stats(
        db,
        since=since,
        until=until
    )

    # 2. 取得した統計結果の辞書をそのまま返す
    return stats
    # --- ここまで ---
