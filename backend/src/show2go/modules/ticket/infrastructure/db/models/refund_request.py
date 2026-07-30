"""SQLAlchemy модель заявки на возврат билета."""

from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from sqlalchemy import DateTime, Index, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from show2go.modules.ticket.infrastructure.db.models.ticket import Base


class RefundRequestModel(Base):
    __tablename__ = "refund_requests"
    __table_args__ = (
        Index("ix_tickets_refund_requests_status", "status"),
        Index("ix_tickets_refund_requests_account_id", "account_id"),
        Index("ix_tickets_refund_requests_ticket_id", "ticket_id"),
        {"schema": "tickets"},
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    ticket_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    account_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    amount_rub: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="new")
    admin_comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    event_title: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    buyer_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
