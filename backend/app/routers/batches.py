from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import date
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Batch, Product
from app.services.expiry_engine import get_expiring_batches, get_expired_batches
from app.routers.auth import get_current_user
from app.database import get_db
import uuid

router = APIRouter(prefix="/batches", tags=["batches"])


class BatchCreate(BaseModel):
    product_id: str
    batch_no: str
    supplier: Optional[str] = None
    purchase_voucher_no: Optional[str] = None
    mfg_date: Optional[date] = None
    expiry_date: date
    quantity_received: float
    quantity_remaining: Optional[float] = None
    purchase_rate: Optional[float] = None
    mrp: Optional[float] = None


class BatchUpdate(BaseModel):
    quantity_remaining: Optional[float] = None
    is_recalled: Optional[int] = None
    recall_reason: Optional[str] = None
    mrp: Optional[float] = None


def _batch_dict(b: Batch, product_name: str = "") -> dict:
    today = date.today()
    days_left = (b.expiry_date - today).days if b.expiry_date else None
    return {
        "id": str(b.id), "product_id": str(b.product_id), "product_name": product_name,
        "batch_no": b.batch_no, "supplier": b.supplier,
        "purchase_voucher_no": b.purchase_voucher_no,
        "mfg_date": b.mfg_date.isoformat() if b.mfg_date else None,
        "expiry_date": b.expiry_date.isoformat() if b.expiry_date else None,
        "days_until_expiry": days_left,
        "quantity_received": b.quantity_received,
        "quantity_remaining": b.quantity_remaining,
        "purchase_rate": b.purchase_rate, "mrp": b.mrp,
        "is_recalled": b.is_recalled, "recall_reason": b.recall_reason,
        "urgency": (
            "expired" if days_left is not None and days_left < 0 else
            "critical" if days_left is not None and days_left <= 30 else
            "warning" if days_left is not None and days_left <= 60 else
            "notice" if days_left is not None and days_left <= 90 else "ok"
        ),
        "created_at": b.created_at.isoformat() if b.created_at else None,
    }


@router.get("")
async def list_batches(
    product_id: Optional[str] = Query(None),
    batch_no: Optional[str] = Query(None),
    expiring_within: Optional[int] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=200),
    _=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Batch, Product).outerjoin(Product, Batch.product_id == Product.id)
    
    if product_id:
        stmt = stmt.where(Batch.product_id == product_id)
    if batch_no:
        stmt = stmt.where(Batch.batch_no.ilike(f"%{batch_no}%"))
    if expiring_within is not None:
        cutoff = date.today()
        from datetime import timedelta
        max_date = date.today() + timedelta(days=expiring_within)
        stmt = stmt.where(
            Batch.expiry_date <= max_date,
            Batch.expiry_date >= cutoff
        )
        
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = await db.scalar(count_stmt) or 0
    
    stmt = stmt.order_by(Batch.expiry_date).offset((page - 1) * size).limit(size)
    result = await db.execute(stmt)
    rows = result.all()
    
    return {
        "total": total, "page": page, "size": size,
        "items": [_batch_dict(b, p.name if p else "") for b, p in rows]
    }


@router.post("", status_code=201)
async def create_batch(payload: BatchCreate, _=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    stmt = select(Product).where(Product.id == payload.product_id)
    result = await db.execute(stmt)
    product = result.scalars().first()
    
    if not product:
        raise HTTPException(404, "Product not found")
        
    data = payload.model_dump()
    if data.get("quantity_remaining") is None:
        data["quantity_remaining"] = data["quantity_received"]
        
    batch = Batch(id=str(uuid.uuid4()), **data)
    batch.is_recalled = 0
    db.add(batch)
    await db.commit()
    await db.refresh(batch)
    
    return _batch_dict(batch, product.name)


@router.put("/{batch_id}")
async def update_batch(batch_id: str, payload: BatchUpdate, _=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    stmt = select(Batch).where(Batch.id == batch_id)
    result = await db.execute(stmt)
    b = result.scalars().first()
    
    if not b:
        raise HTTPException(404, "Batch not found")
        
    update_data = payload.model_dump(exclude_none=True)
    for field, value in update_data.items():
        setattr(b, field, value)
        
    await db.commit()
    await db.refresh(b)
    
    stmt_p = select(Product).where(Product.id == b.product_id)
    result_p = await db.execute(stmt_p)
    p = result_p.scalars().first()
    
    return _batch_dict(b, p.name if p else "")


@router.get("/alerts/expiring")
async def expiring_alerts(days: int = Query(90, ge=1, le=365), _=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    items = await get_expiring_batches(db, days)
    return {"items": items, "days_window": days}


@router.get("/alerts/expired")
async def expired_alerts(_=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    items = await get_expired_batches(db)
    return {"items": items}


@router.get("/search/{batch_no}")
async def search_by_batch(batch_no: str, _=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    stmt = (
        select(Batch, Product)
        .outerjoin(Product, Batch.product_id == Product.id)
        .where(Batch.batch_no.ilike(f"%{batch_no}%"))
    )
    result = await db.execute(stmt)
    rows = result.all()
    
    return [_batch_dict(b, p.name if p else "") for b, p in rows]
