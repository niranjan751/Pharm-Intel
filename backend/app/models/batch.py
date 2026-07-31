from sqlalchemy import Column, String, Float, Integer, Date, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, date, timezone
from typing import Optional
import uuid
from app.database import Base

def generate_uuid():
    return str(uuid.uuid4())

class Batch(Base):
    __tablename__ = "batches"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"), index=True, nullable=False)
    batch_no: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    supplier: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    purchase_voucher_no: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    mfg_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    expiry_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)

    quantity_received: Mapped[float] = mapped_column(Float, default=0.0)
    quantity_remaining: Mapped[float] = mapped_column(Float, default=0.0)
    purchase_rate: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    mrp: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    is_recalled: Mapped[int] = mapped_column(Integer, default=0)
    recall_reason: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
