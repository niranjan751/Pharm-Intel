"""
Smart restock engine — cross-references high-sales + low-stock to produce
a prioritised restock list with seasonal demand awareness.
"""
from datetime import date, timedelta
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Product, Sale

SEASONAL_BOOST = {
    3: ["ors", "oral rehydration", "paracetamol", "electrolyte", "antidiarrheal"],
    4: ["ors", "oral rehydration", "paracetamol", "electrolyte"],
    5: ["ors", "oral rehydration", "paracetamol", "antidiarrheal"],
    6: ["ors", "antifungal", "paracetamol"],
    7: ["cough", "cold", "fever", "antifungal", "antibiotic", "ors"],
    8: ["cough", "cold", "fever", "antifungal"],
    9: ["cough", "cold", "antibiotic"],
    11: ["cough syrup", "antihistamine", "vitamin c"],
    12: ["cough syrup", "antihistamine", "vitamin c", "analgesic"],
    1: ["cough syrup", "antihistamine"],
    2: ["cough syrup", "antihistamine"],
}


async def get_restock_list(db: AsyncSession, lookback_days: int = 30) -> list[dict]:
    from_date = date.today() - timedelta(days=lookback_days)
    current_month = date.today().month
    seasonal_keywords = SEASONAL_BOOST.get(current_month, [])

    stmt = select(Sale).where(Sale.sale_date >= from_date)
    result = await db.execute(stmt)
    sales = result.scalars().all()
    
    sales_by_product: dict = {}
    for sale in sales:
        pid = str(sale.product_id)
        sales_by_product[pid] = sales_by_product.get(pid, 0.0) + (sale.quantity or 0.0)

    stmt_p = select(Product).where(Product.is_active == True)
    result_p = await db.execute(stmt_p)
    products = result_p.scalars().all()

    results = []
    for product in products:
        pid = str(product.id)
        total_sold = sales_by_product.get(pid, 0.0)
        stock = product.current_stock or 0.0
        reorder = product.reorder_level or 10

        if stock > reorder * 2 and total_sold == 0:
            continue

        daily_velocity = total_sold / lookback_days if lookback_days > 0 else 0
        days_cover = (stock / daily_velocity) if daily_velocity > 0 else 9999

        below_reorder = stock <= reorder
        out_of_stock = stock <= 0
        product_name_lower = product.name.lower()
        seasonal = any(kw in product_name_lower for kw in seasonal_keywords)

        priority_score = 0
        if out_of_stock:
            priority_score += 100
        elif below_reorder:
            priority_score += 50
        if daily_velocity > 0:
            priority_score += min(int(daily_velocity * 10), 40)
        if seasonal:
            priority_score += 20
        if days_cover < 7:
            priority_score += 30

        if priority_score < 10 and not below_reorder:
            continue

        urgency = "critical" if out_of_stock else ("high" if below_reorder else "medium")
        results.append({
            "product_id": pid,
            "product_name": product.name,
            "current_stock": stock,
            "reorder_level": reorder,
            "daily_sales_avg": round(daily_velocity, 2),
            "days_of_stock_left": round(days_cover, 1) if days_cover < 9999 else None,
            "total_sold_last_30d": total_sold,
            "seasonal_demand": seasonal,
            "urgency": urgency,
            "priority_score": priority_score,
        })

    results.sort(key=lambda x: x["priority_score"], reverse=True)
    return results
