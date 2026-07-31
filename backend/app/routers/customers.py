from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
from datetime import date
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Customer, Sale, Product, CustomerType
from app.services.refill_predictor import predict_refill_date, get_customers_due_for_refill
from app.routers.auth import get_current_user
from app.database import get_db
import uuid

router = APIRouter(prefix="/customers", tags=["customers"])


class CustomerCreate(BaseModel):
    name: str
    phone: Optional[str] = None
    whatsapp_number: Optional[str] = None
    email: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    chronic_conditions: Optional[str] = None
    customer_type: CustomerType = CustomerType.ONE_TIME
    whatsapp_opted_in: bool = False
    sms_opted_in: bool = False
    tally_party_name: Optional[str] = None


class CustomerUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    whatsapp_number: Optional[str] = None
    email: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    chronic_conditions: Optional[str] = None
    customer_type: Optional[CustomerType] = None
    whatsapp_opted_in: Optional[bool] = None
    sms_opted_in: Optional[bool] = None


def _customer_dict(c: Customer) -> dict:
    return {
        "id": str(c.id), "name": c.name, "phone": c.phone, "whatsapp_number": c.whatsapp_number,
        "email": c.email, "age": c.age, "gender": c.gender,
        "chronic_conditions": c.chronic_conditions, "customer_type": c.customer_type.value if c.customer_type else None,
        "whatsapp_opted_in": c.whatsapp_opted_in, "sms_opted_in": c.sms_opted_in,
        "last_purchase_date": c.last_purchase_date.isoformat() if c.last_purchase_date else None,
        "total_purchases": c.total_purchases,
        "predicted_refill_date": c.predicted_refill_date.isoformat() if c.predicted_refill_date else None,
        "tally_party_name": c.tally_party_name, "is_active": c.is_active,
        "created_at": c.created_at.isoformat() if c.created_at else None,
    }


@router.get("")
async def list_customers(
    search: Optional[str] = Query(None),
    customer_type: Optional[CustomerType] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=200),
    _=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Customer).where(Customer.is_active == True)
    
    if search:
        stmt = stmt.where(
            or_(
                Customer.name.ilike(f"%{search}%"),
                Customer.phone.ilike(f"%{search}%"),
            )
        )
    if customer_type:
        stmt = stmt.where(Customer.customer_type == customer_type)
        
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = await db.scalar(count_stmt) or 0
    
    stmt = stmt.order_by(Customer.name).offset((page - 1) * size).limit(size)
    result = await db.execute(stmt)
    items = result.scalars().all()
    
    return {"total": total, "page": page, "size": size, "items": [_customer_dict(c) for c in items]}


@router.post("", status_code=201)
async def create_customer(payload: CustomerCreate, _=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    c = Customer(id=str(uuid.uuid4()), **payload.model_dump())
    c.is_active = True
    c.total_purchases = 0
    db.add(c)
    await db.commit()
    await db.refresh(c)
    return _customer_dict(c)


@router.get("/refills/due")
async def refills_due(
    within_days: int = Query(7, ge=1, le=30),
    _=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    items = await get_customers_due_for_refill(db, within_days)
    return {"items": items, "within_days": within_days}


@router.get("/{customer_id}")
async def get_customer(customer_id: str, _=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    stmt = select(Customer).where(Customer.id == customer_id)
    result = await db.execute(stmt)
    c = result.scalars().first()
    
    if not c:
        raise HTTPException(404, "Customer not found")
    return _customer_dict(c)


@router.put("/{customer_id}")
async def update_customer(customer_id: str, payload: CustomerUpdate, _=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    stmt = select(Customer).where(Customer.id == customer_id)
    result = await db.execute(stmt)
    c = result.scalars().first()
    
    if not c:
        raise HTTPException(404, "Customer not found")
        
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(c, field, value)
        
    await db.commit()
    await db.refresh(c)
    return _customer_dict(c)


@router.get("/{customer_id}/history")
async def purchase_history(
    customer_id: str,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    _=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Customer).where(Customer.id == customer_id)
    result = await db.execute(stmt)
    c = result.scalars().first()
    
    if not c:
        raise HTTPException(404, "Customer not found")
        
    stmt_sales = select(Sale).where(Sale.customer_id == customer_id)
    count_stmt = select(func.count()).select_from(stmt_sales.subquery())
    total = await db.scalar(count_stmt) or 0
    
    stmt_sales = (
        select(Sale, Product)
        .outerjoin(Product, Sale.product_id == Product.id)
        .where(Sale.customer_id == customer_id)
        .order_by(Sale.sale_date.desc())
        .offset((page - 1) * size)
        .limit(size)
    )
    result_sales = await db.execute(stmt_sales)
    rows = result_sales.all()
    
    return {
        "customer": _customer_dict(c), "total": total,
        "items": [
            {
                "sale_id": sale.id, "voucher_no": sale.voucher_no, "sale_date": sale.sale_date.isoformat(),
                "product_id": product.id if product else None, 
                "product_name": product.name if product else None, 
                "schedule": product.schedule.value if product and product.schedule else None,
                "quantity": sale.quantity, "amount": sale.amount,
                "prescription_present": sale.prescription_present,
            }
            for sale, product in rows
        ],
    }


@router.get("/{customer_id}/refill/{product_id}")
async def refill_prediction(customer_id: str, product_id: str, _=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await predict_refill_date(db, customer_id, product_id)

