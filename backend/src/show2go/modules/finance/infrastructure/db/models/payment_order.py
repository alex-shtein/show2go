"""SQLAlchemy-модель платёжного заказа."""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import DateTime, Index, Numeric, String, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from show2go.modules.finance.infrastructure.db.models.base import Base


class PaymentOrderModel(Base):
    """Заказ оплаты билета: наш externalId ↔ orderId банка."""

    __tablename__ = "payment_orders"
    __table_args__ = (
        Index("ix_finance_payment_orders_account_id", "account_id"),
        Index("ix_finance_payment_orders_status", "status"),
        Index("ix_finance_payment_orders_expires_at", "expires_at"),
        {"schema": "finance"},
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, nullable=False)
    account_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    event_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    tier_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    amount_rub: Mapped[Decimal] = mapped_column(Numeric(precision=18, scale=2), nullable=False)
    showcash_applied: Mapped[Decimal] = mapped_column(Numeric(precision=18, scale=2), nullable=False)
    event_title: Mapped[str] = mapped_column(String(200), nullable=False)
    tier_name: Mapped[str] = mapped_column(String(100), nullable=False)
    cashback_percent: Mapped[Decimal] = mapped_column(Numeric(precision=5, scale=2), nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    bank_order_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    ticket_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Отложенный кэшбэк: начисляется через N дней после starts_at события, не сразу.
    event_starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cashback_credited_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )

    def __repr__(self) -> str:
        return f"<PaymentOrderModel(id={self.id!s}, status={self.status!r}, amount_rub={self.amount_rub})>"
