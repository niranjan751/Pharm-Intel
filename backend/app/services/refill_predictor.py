"""
Refill predictor — estimates when a chronic patient will run out of medicine.
"""
from datetime import date, timedelta
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Customer, Sale


async def predict_refill_date(db: AsyncSession, customer_id: str, product_id: str) -> dict:
    stmt = (
        select(Sale)
        .where(
            Sale.customer_id == customer_id,
            Sale.product_id == product_id,
        )
        .order_by(Sale.sale_date.desc())
        .limit(5)
    )
    result = await db.execute(stmt)
    purchases = result.scalars().all()

    if not purchases:
        return {"predicted_refill_date": None, "confidence": "none"}

    avg_qty = sum(p.quantity for p in purchases) / len(purchases)

    if len(purchases) >= 2:
        dates = sorted([p.sale_date for p in purchases])
        gaps = [(dates[i + 1] - dates[i]).days for i in range(len(dates) - 1)]
        avg_gap = sum(gaps) / len(gaps)
    else:
        avg_gap = 30

    last_purchase = purchases[0].sale_date
    predicted = last_purchase + timedelta(days=int(avg_gap))
    days_until = (predicted - date.today()).days

    return {
        "customer_id": str(customer_id),
        "product_id": str(product_id),
        "last_purchase_date": last_purchase.isoformat(),
        "avg_days_between_purchases": round(avg_gap, 1),
        "avg_quantity_per_purchase": round(avg_qty, 1),
        "predicted_refill_date": predicted.isoformat(),
        "days_until_refill": days_until,
        "confidence": "high" if len(purchases) >= 3 else "medium" if len(purchases) == 2 else "low",
    }


async def get_customers_due_for_refill(db: AsyncSession, within_days: int = 7) -> list[dict]:
    cutoff = date.today() + timedelta(days=within_days)
    today = date.today()
    
    stmt = (
        select(Customer)
        .where(
            Customer.predicted_refill_date.isnot(None),
            Customer.predicted_refill_date <= cutoff,
            Customer.predicted_refill_date >= today,
            Customer.is_active == True,
        )
    )
    result = await db.execute(stmt)
    customers = result.scalars().all()

    return [
        {
            "customer_id": c.id,
            "name": c.name,
            "phone": c.phone,
            "whatsapp_number": c.whatsapp_number,
            "whatsapp_opted_in": c.whatsapp_opted_in,
            "predicted_refill_date": c.predicted_refill_date.isoformat() if c.predicted_refill_date else None,
            "days_until_refill": (c.predicted_refill_date - today).days if c.predicted_refill_date else None,
            "customer_type": c.customer_type.value,
        }
        for c in customers
    ]
