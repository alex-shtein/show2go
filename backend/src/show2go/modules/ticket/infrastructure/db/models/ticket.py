"""SQLAlchemy модель билета."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import Boolean, DateTime, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class TicketModel(Base):
    __tablename__ = "tickets"
    __table_args__ = {"schema": "tickets"}

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    event_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False, index=True)
    account_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False, index=True)
    qr_token: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    price_paid: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(20), nullable=False)
    buyer_first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    buyer_last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    buyer_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    buyer_username: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    scanned_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    is_used: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    used_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_refunded: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    refunded_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    tier_id: Mapped[Optional[UUID]] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    tier_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
