from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from typing import Optional
from datetime import date
import io
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Prescription, Product
from app.services.pdf_export import (
    generate_prescription_compliance_pdf,
    generate_expiry_report_pdf,
    generate_restock_pdf,
)
from app.services.expiry_engine import get_expiring_batches, get_expired_batches
from app.services.restock_engine import get_restock_list
from app.routers.auth import get_current_user
from app.database import get_db
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment

router = APIRouter(prefix="/reports", tags=["reports"])


async def _rx_rows_for_report(db: AsyncSession, from_date=None, to_date=None, schedule=None):
    stmt = (
        select(Prescription, Product)
        .outerjoin(Product, Prescription.product_id == Product.id)
    )
    
    if from_date:
        stmt = stmt.where(Prescription.prescription_date >= from_date)
    if to_date:
        stmt = stmt.where(Prescription.prescription_date <= to_date)
    if schedule:
        stmt = stmt.where(Product.schedule == schedule)
        
    stmt = stmt.order_by(Prescription.prescription_date.desc())
    result = await db.execute(stmt)
    rows = result.all()

    report_rows = []
    for rx, p in rows:
        report_rows.append({
            "sale_voucher_no": rx.sale_voucher_no or "",
            "patient_name": rx.patient_name,
            "doctor_name": rx.doctor_name,
            "doctor_reg_no": rx.doctor_reg_no or "",
            "product_name": p.name if p else "",
            "schedule": p.schedule.value if p and p.schedule else "",
            "quantity": rx.quantity,
            "prescription_date": rx.prescription_date.isoformat() if rx.prescription_date else "",
            "flagged": rx.flagged,
        })
    return report_rows


@router.get("/prescription-compliance/pdf")
async def rx_compliance_pdf(
    from_date: Optional[date] = Query(None),
    to_date: Optional[date] = Query(None),
    pharmacy_name: str = Query("My Pharmacy"),
    _=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows = await _rx_rows_for_report(db, from_date, to_date)
    pdf_bytes = generate_prescription_compliance_pdf(rows, pharmacy_name, from_date, to_date)
    return StreamingResponse(
        io.BytesIO(pdf_bytes), media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=prescription_compliance.pdf"},
    )


@router.get("/prescription-compliance/excel")
async def rx_compliance_excel(
    from_date: Optional[date] = Query(None),
    to_date: Optional[date] = Query(None),
    _=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows = await _rx_rows_for_report(db, from_date, to_date)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Prescription Compliance"
    headers = ["Voucher No", "Patient", "Doctor", "Reg No", "Drug", "Schedule", "Qty", "Rx Date", "Flagged"]
    header_fill = PatternFill("solid", fgColor="00C896")
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")
    for row_idx, r in enumerate(rows, 2):
        ws.append([
            r["sale_voucher_no"], r["patient_name"], r["doctor_name"], r["doctor_reg_no"],
            r["product_name"], r["schedule"], r["quantity"], r["prescription_date"],
            "YES" if r["flagged"] else "NO",
        ])
        if r["flagged"]:
            red_fill = PatternFill("solid", fgColor="FFCCCC")
            for col in range(1, len(headers) + 1):
                ws.cell(row=row_idx, column=col).fill = red_fill
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(buf, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                             headers={"Content-Disposition": "attachment; filename=prescription_compliance.xlsx"})


@router.get("/expiry/pdf")
async def expiry_pdf(days: int = Query(90), pharmacy_name: str = Query("My Pharmacy"),
                     _=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    expiring = await get_expiring_batches(db, days)
    expired = await get_expired_batches(db)
    items = expiring + expired
    pdf_bytes = generate_expiry_report_pdf(items, pharmacy_name)
    return StreamingResponse(io.BytesIO(pdf_bytes), media_type="application/pdf",
                             headers={"Content-Disposition": "attachment; filename=expiry_report.pdf"})


@router.get("/restock/pdf")
async def restock_pdf(pharmacy_name: str = Query("My Pharmacy"), _=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    items = await get_restock_list(db)
    pdf_bytes = generate_restock_pdf(items, pharmacy_name)
    return StreamingResponse(io.BytesIO(pdf_bytes), media_type="application/pdf",
                             headers={"Content-Disposition": "attachment; filename=restock_priority.pdf"})
