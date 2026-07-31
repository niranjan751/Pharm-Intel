from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
from datetime import date
from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Prescription, Product, Sale, DrugSchedule
from app.routers.auth import get_current_user
from app.database import get_db
import uuid

router = APIRouter(prefix="/prescriptions", tags=["prescriptions"])


class PrescriptionCreate(BaseModel):
    sale_voucher_no: Optional[str] = None
    sale_id: Optional[str] = None
    patient_name: str
    patient_age: Optional[int] = None
    patient_gender: Optional[str] = None
    doctor_name: str
    doctor_reg_no: Optional[str] = None
    hospital: Optional[str] = None
    product_id: str
    quantity: float
    dosage_instructions: Optional[str] = None
    prescription_date: date
    notes: Optional[str] = None


def _rx_dict(rx: Prescription, product_name: str = "", schedule: str = "") -> dict:
    return {
        "id": str(rx.id),
        "sale_voucher_no": rx.sale_voucher_no,
        "patient_name": rx.patient_name,
        "patient_age": rx.patient_age,
        "patient_gender": rx.patient_gender,
        "doctor_name": rx.doctor_name,
        "doctor_reg_no": rx.doctor_reg_no,
        "hospital": rx.hospital,
        "product_id": str(rx.product_id),
        "product_name": product_name,
        "schedule": schedule,
        "quantity": rx.quantity,
        "dosage_instructions": rx.dosage_instructions,
        "prescription_date": rx.prescription_date.isoformat() if rx.prescription_date else None,
        "dispensed_date": rx.dispensed_date.isoformat() if rx.dispensed_date else None,
        "flagged": rx.flagged,
        "flag_reason": rx.flag_reason,
        "notes": rx.notes,
        "created_at": rx.created_at.isoformat() if rx.created_at else None,
    }


@router.get("")
async def list_prescriptions(
    search: Optional[str] = Query(None),
    flagged_only: bool = Query(False),
    from_date: Optional[date] = Query(None),
    to_date: Optional[date] = Query(None),
    schedule: Optional[DrugSchedule] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=200),
    _=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Prescription, Product).outerjoin(Product, Prescription.product_id == Product.id)
    
    if search:
        stmt = stmt.where(
            or_(
                Prescription.patient_name.ilike(f"%{search}%"),
                Prescription.doctor_name.ilike(f"%{search}%"),
                Prescription.sale_voucher_no.ilike(f"%{search}%"),
            )
        )
    if flagged_only:
        stmt = stmt.where(Prescription.flagged == True)
    if from_date:
        stmt = stmt.where(Prescription.prescription_date >= from_date)
    if to_date:
        stmt = stmt.where(Prescription.prescription_date <= to_date)
    if schedule:
        stmt = stmt.where(Product.schedule == schedule)
        
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = await db.scalar(count_stmt) or 0
    
    stmt = stmt.order_by(Prescription.prescription_date.desc()).offset((page - 1) * size).limit(size)
    result = await db.execute(stmt)
    rows = result.all()
    
    return {
        "total": total, "page": page, "size": size,
        "items": [
            _rx_dict(rx, p.name if p else "", p.schedule.value if p and p.schedule else "")
            for rx, p in rows
        ],
    }


@router.post("", status_code=201)
async def create_prescription(payload: PrescriptionCreate, current_user=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    stmt = select(Product).where(Product.id == payload.product_id)
    result = await db.execute(stmt)
    product = result.scalars().first()
    
    if not product:
        raise HTTPException(404, "Product not found")
        
    data = payload.model_dump()
            
    rx = Prescription(
        id=str(uuid.uuid4()),
        **data,
        verified_by=current_user.id,
        flagged=False
    )
    db.add(rx)
    await db.commit()
    await db.refresh(rx)
    
    if payload.sale_voucher_no:
        stmt_sale = select(Sale).where(Sale.voucher_no == payload.sale_voucher_no)
        result_sale = await db.execute(stmt_sale)
        sale = result_sale.scalars().first()
        
        if sale:
            sale.prescription_present = True
            sale.prescription_id = rx.id
            await db.commit()
            
    return _rx_dict(rx, product.name, product.schedule.value if product.schedule else "")


@router.get("/flagged/summary")
async def flagged_summary(_=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    total = await db.scalar(select(func.count(Prescription.id))) or 0
    flagged = await db.scalar(select(func.count(Prescription.id)).where(Prescription.flagged == True)) or 0
    return {"total": total, "flagged": flagged, "compliant": total - flagged}


@router.put("/{rx_id}/resolve-flag")
async def resolve_flag(rx_id: str, _=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    stmt = select(Prescription).where(Prescription.id == rx_id)
    result = await db.execute(stmt)
    rx = result.scalars().first()
    
    if not rx:
        raise HTTPException(404, "Prescription not found")
        
    rx.flagged = False
    rx.flag_reason = None
    await db.commit()
    return {"detail": "Flag resolved"}


@router.get("/{rx_id}")
async def get_prescription(rx_id: str, _=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    stmt = select(Prescription).where(Prescription.id == rx_id)
    result = await db.execute(stmt)
    rx = result.scalars().first()
    
    if not rx:
        raise HTTPException(404, "Prescription not found")
        
    stmt_p = select(Product).where(Product.id == rx.product_id)
    result_p = await db.execute(stmt_p)
    p = result_p.scalars().first()
    
    return _rx_dict(rx, p.name if p else "", p.schedule.value if p and p.schedule else "")
