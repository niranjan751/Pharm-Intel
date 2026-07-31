from sqlalchemy import Column, String, Boolean, Integer, Date, DateTime, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, date, timezone
from typing import Optional
import enum
import uuid
from app.database import Base

def generate_uuid():
    return str(uuid.uuid4())

class CustomerType(str, enum.Enum):
    REGULAR = "regular"
    CHRONIC = "chronic"
    ONE_TIME = "one_time"

class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    tally_party_name: Mapped[Optional[str]] = mapped_column(String(255), index=True, nullable=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(50), index=True, nullable=True)
    whatsapp_number: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Medical profile
    age: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    gender: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    chronic_conditions: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)  # comma-separated

    # Classification
    customer_type: Mapped[CustomerType] = mapped_column(SQLEnum(CustomerType), default=CustomerType.ONE_TIME)
    whatsapp_opted_in: Mapped[bool] = mapped_column(Boolean, default=False)
    sms_opted_in: Mapped[bool] = mapped_column(Boolean, default=False)

    # Purchase stats
    last_purchase_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    total_purchases: Mapped[int] = mapped_column(Integer, default=0)
    predicted_refill_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
