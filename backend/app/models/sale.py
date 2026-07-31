from sqlalchemy import Column, String, Float, Boolean, Date, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, date, timezone
from typing import Optional
import uuid
from app.database import Base

def generate_uuid():
    return str(uuid.uuid4())

class Sale(Base):
    __tablename__ = "sales"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    voucher_no: Mapped[Optional[str]] = mapped_column(String(255), index=True, nullable=True)
    customer_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("customers.id"), nullable=True)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"), nullable=False)
    batch_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("batches.id"), nullable=True)

    quantity: Mapped[float] = mapped_column(Float, nullable=False)
    rate: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    discount_pct: Mapped[float] = mapped_column(Float, default=0.0)
    amount: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    sale_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    synced_from_tally: Mapped[bool] = mapped_column(Boolean, default=False)
    tally_guid: Mapped[Optional[str]] = mapped_column(String(255), unique=True, index=True, nullable=True)

    # Prescription flag
    prescription_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("prescriptions.id"), nullable=True)
    requires_prescription: Mapped[bool] = mapped_column(Boolean, default=False)
    prescription_present: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
