from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.restock_engine import get_restock_list
from app.routers.auth import get_current_user
from app.database import get_db

router = APIRouter(prefix="/restock", tags=["restock"])


@router.get("")
async def restock_list(
    lookback_days: int = Query(30, ge=7, le=90),
    _=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    items = await get_restock_list(db, lookback_days)
    critical = [i for i in items if i["urgency"] == "critical"]
    high = [i for i in items if i["urgency"] == "high"]
    medium = [i for i in items if i["urgency"] == "medium"]
    return {
        "total": len(items),
        "critical_count": len(critical),
        "high_count": len(high),
        "medium_count": len(medium),
        "lookback_days": lookback_days,
        "items": items,
    }
