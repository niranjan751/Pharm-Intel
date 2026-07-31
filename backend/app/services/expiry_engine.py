"""
Expiry alert engine — computes which batches are expiring within N days.
"""
from datetime import date, timedelta
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Batch, Product


async def get_expiring_batches(db: AsyncSession, days: int = 90) -> list[dict]:
    cutoff = date.today() + timedelta(days=days)
    today = date.today()
    
    stmt = (
        select(Batch, Product.name)
        .join(Product, Batch.product_id == Product.id)
        .where(
            Batch.expiry_date >= today,
            Batch.expiry_date <= cutoff,
            Batch.quantity_remaining > 0,
            Batch.is_recalled == 0,
        )
        .order_by(Batch.expiry_date)
    )
    result = await db.execute(stmt)
    rows = result.all()

    output = []
    for batch, product_name in rows:
        days_left = (batch.expiry_date - today).days
        output.append({
            "batch_id": batch.id,
            "batch_no": batch.batch_no,
            "product_id": batch.product_id,
            "product_name": product_name,
            "expiry_date": batch.expiry_date.isoformat(),
            "days_left": days_left,
            "quantity_remaining": batch.quantity_remaining,
            "urgency": "critical" if days_left <= 30 else ("warning" if days_left <= 60 else "notice"),
        })
    return output


async def get_expired_batches(db: AsyncSession) -> list[dict]:
    today = date.today()
    stmt = (
        select(Batch, Product.name)
        .join(Product, Batch.product_id == Product.id)
        .where(
            Batch.expiry_date < today,
            Batch.quantity_remaining > 0,
            Batch.is_recalled == 0,
        )
        .order_by(Batch.expiry_date)
    )
    result = await db.execute(stmt)
    rows = result.all()

    return [
        {
            "batch_id": batch.id,
            "batch_no": batch.batch_no,
            "product_name": product_name,
            "expiry_date": batch.expiry_date.isoformat(),
            "days_overdue": (today - batch.expiry_date).days,
            "quantity_remaining": batch.quantity_remaining,
            "urgency": "expired",
        }
        for batch, product_name in rows
    ]
