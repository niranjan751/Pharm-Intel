from fastapi import APIRouter, Depends, Query
from typing import Optional
from datetime import date
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.tally_sync import sync_stock_from_tally, sync_sales_from_tally
from app.models import TallySyncLog
from app.routers.auth import get_current_user
from app.database import get_db

router = APIRouter(prefix="/tally", tags=["tally"])


@router.post("/sync/stock")
async def sync_stock(_=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await sync_stock_from_tally(db)


@router.post("/sync/sales")
async def sync_sales(
    from_date: Optional[date] = Query(None),
    to_date: Optional[date] = Query(None),
    _=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await sync_sales_from_tally(db, from_date, to_date)


@router.post("/sync/full")
async def sync_full(_=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    stock = await sync_stock_from_tally(db)
    sales = await sync_sales_from_tally(db)
    return {"stock": stock, "sales": sales}


@router.get("/sync/logs")
async def sync_logs(page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100),
                    _=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    stmt = select(TallySyncLog)
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = await db.scalar(count_stmt) or 0
    
    stmt = stmt.order_by(TallySyncLog.created_at.desc()).offset((page - 1) * size).limit(size)
    result = await db.execute(stmt)
    items = result.scalars().all()
    
    return {
        "total": total,
        "items": [
            {
                "id": str(l.id), "sync_type": l.sync_type, "status": l.status.value if l.status else None,
                "records_synced": l.records_synced, "records_failed": l.records_failed,
                "error_detail": l.error_detail,
                "started_at": l.started_at.isoformat() if l.started_at else None,
                "completed_at": l.completed_at.isoformat() if l.completed_at else None,
                "triggered_by": l.triggered_by,
            }
            for l in items
        ],
    }
