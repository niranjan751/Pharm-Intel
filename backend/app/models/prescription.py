from sqlalchemy import Column, String, Float, Integer, Boolean, Date, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, date, timezone
from typing import Optional
import uuid
from app.database import Base

def generate_uuid():
    return str(uuid.uuid4())

class Prescription(Base):
    __tablename__ = "prescriptions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    sale_voucher_no: Mapped[Optional[str]] = mapped_column(String(255), index=True, nullable=True)
    sale_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("sales.id"), nullable=True)

    # Patient info
    patient_name: Mapped[str] = mapped_column(String(255), nullable=False)
    patient_age: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    patient_gender: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    # Doctor info
    doctor_name: Mapped[str] = mapped_column(String(255), nullable=False)
    doctor_reg_no: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    hospital: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Drug details
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"), nullable=False)
    quantity: Mapped[float] = mapped_column(Float, nullable=False)
    dosage_instructions: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Dates
    prescription_date: Mapped[date] = mapped_column(Date, nullable=False)
    dispensed_date: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Audit
    verified_by: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    flagged: Mapped[bool] = mapped_column(Boolean, default=False)
    flag_reason: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
