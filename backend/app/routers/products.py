from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Product, DrugSchedule
from app.routers.auth import get_current_user
from app.database import get_db
import uuid

router = APIRouter(prefix="/products", tags=["products"])


class ProductCreate(BaseModel):
    name: str
    generic_name: Optional[str] = None
    salt_composition: Optional[str] = None
    manufacturer: Optional[str] = None
    category: Optional[str] = None
    schedule: DrugSchedule = DrugSchedule.NONE
    is_otc: bool = True
    requires_prescription: bool = False
    reorder_level: int = 10
    current_stock: float = 0.0
    mrp: Optional[float] = None
    unit: str = "strip"
    hsn_code: Optional[str] = None


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    generic_name: Optional[str] = None
    salt_composition: Optional[str] = None
    manufacturer: Optional[str] = None
    category: Optional[str] = None
    schedule: Optional[DrugSchedule] = None
    is_otc: Optional[bool] = None
    requires_prescription: Optional[bool] = None
    reorder_level: Optional[int] = None
    current_stock: Optional[float] = None
    mrp: Optional[float] = None
    unit: Optional[str] = None
    is_active: Optional[bool] = None


def _product_dict(p: Product) -> dict:
    return {
        "id": str(p.id), "tally_id": p.tally_id, "name": p.name, "generic_name": p.generic_name,
        "salt_composition": p.salt_composition, "manufacturer": p.manufacturer,
        "category": p.category, "schedule": p.schedule.value if p.schedule else None, "is_otc": p.is_otc,
        "requires_prescription": p.requires_prescription, "hsn_code": p.hsn_code,
        "unit": p.unit, "reorder_level": p.reorder_level, "current_stock": p.current_stock,
        "mrp": p.mrp, "is_active": p.is_active,
        "created_at": p.created_at.isoformat() if p.created_at else None,
    }


@router.get("")
async def list_products(
    search: Optional[str] = Query(None),
    schedule: Optional[DrugSchedule] = Query(None),
    category: Optional[str] = Query(None),
    low_stock: bool = Query(False),
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=200),
    _=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Product).where(Product.is_active == True)
    
    if search:
        stmt = stmt.where(
            or_(
                Product.name.ilike(f"%{search}%"),
                Product.generic_name.ilike(f"%{search}%"),
                Product.salt_composition.ilike(f"%{search}%"),
            )
        )
    if schedule:
        stmt = stmt.where(Product.schedule == schedule)
    if category:
        stmt = stmt.where(Product.category.ilike(f"%{category}%"))
    if low_stock:
        stmt = stmt.where(Product.current_stock <= Product.reorder_level)

    # Count total
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = await db.scalar(count_stmt) or 0

    # Get items
    stmt = stmt.order_by(Product.name).offset((page - 1) * size).limit(size)
    result = await db.execute(stmt)
    items = result.scalars().all()
    
    return {"total": total, "page": page, "size": size, "items": [_product_dict(p) for p in items]}


@router.post("", status_code=201)
async def create_product(payload: ProductCreate, _=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    data = payload.model_dump()
    if data["schedule"] in (DrugSchedule.H, DrugSchedule.H1, DrugSchedule.X):
        data["requires_prescription"] = True
        data["is_otc"] = False
        
    product = Product(id=str(uuid.uuid4()), **data)
    db.add(product)
    await db.commit()
    await db.refresh(product)
    return _product_dict(product)


@router.get("/schedules/summary")
async def schedule_summary(_=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    stmt = select(Product.schedule, func.count(Product.id)).group_by(Product.schedule)
    result = await db.execute(stmt)
    rows = result.all()
    
    return {row[0].value if row[0] else "NONE": row[1] for row in rows}


@router.get("/{product_id}")
async def get_product(product_id: str, _=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    stmt = select(Product).where(Product.id == product_id)
    result = await db.execute(stmt)
    p = result.scalars().first()
    
    if not p:
        raise HTTPException(404, "Product not found")
    return _product_dict(p)


@router.put("/{product_id}")
async def update_product(product_id: str, payload: ProductUpdate, _=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    stmt = select(Product).where(Product.id == product_id)
    result = await db.execute(stmt)
    p = result.scalars().first()
    
    if not p:
        raise HTTPException(404, "Product not found")
        
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(p, field, value)
        
    if p.schedule in (DrugSchedule.H, DrugSchedule.H1, DrugSchedule.X):
        p.requires_prescription = True
        p.is_otc = False
        
    await db.commit()
    await db.refresh(p)
    return _product_dict(p)


@router.delete("/{product_id}")
async def delete_product(product_id: str, _=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    stmt = select(Product).where(Product.id == product_id)
    result = await db.execute(stmt)
    p = result.scalars().first()
    
    if not p:
        raise HTTPException(404, "Product not found")
        
    p.is_active = False
    await db.commit()
    return {"detail": "Product deactivated"}
