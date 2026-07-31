from sqlalchemy import Column, String, Boolean, Float, Integer, Enum as SQLEnum, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, timezone
from typing import Optional
import enum
import uuid
from app.database import Base

def generate_uuid():
    return str(uuid.uuid4())

class DrugSchedule(str, enum.Enum):
    NONE = "NONE"
    H = "H"
    H1 = "H1"
    X = "X"
    G = "G"

class Product(Base):
    __tablename__ = "products"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    tally_id: Mapped[Optional[str]] = mapped_column(String(255), unique=True, index=True, nullable=True)
    name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    generic_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    salt_composition: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    manufacturer: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    category: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    schedule: Mapped[DrugSchedule] = mapped_column(SQLEnum(DrugSchedule), default=DrugSchedule.NONE)
    is_otc: Mapped[bool] = mapped_column(Boolean, default=True)
    requires_prescription: Mapped[bool] = mapped_column(Boolean, default=False)
    hsn_code: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    unit: Mapped[str] = mapped_column(String(50), default="strip")
    reorder_level: Mapped[int] = mapped_column(Integer, default=10)
    current_stock: Mapped[float] = mapped_column(Float, default=0.0)
    mrp: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
