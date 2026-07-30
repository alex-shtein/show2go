"""SQLAlchemy-модель транзакции."""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy import DateTime, Index, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from show2go.modules.finance.domain.value_objects.enums import CurrencyType, DirectionType, TransactionType
from show2go.modules.finance.infrastructure.db.models.base import Base


class TransactionModel(Base):
    """Неизменяемая запись журнала финансовых операций."""

    __tablename__ = "transactions"
    __table_args__ = (
        Index("ix_finance_transactions_account_id", "account_id"),
        Index("ix_finance_transactions_created_at", "created_at"),
        Index("ix_finance_transactions_reference_id", "reference_id"),
        {"schema": "finance"},
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, nullable=False)
    account_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    type: Mapped[TransactionType] = mapped_column(
        sa.Enum(TransactionType, native_enum=False), nullable=False
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(precision=18, scale=2), nullable=False)
    currency: Mapped[CurrencyType] = mapped_column(
        sa.Enum(CurrencyType, native_enum=False), nullable=False
    )
    direction: Mapped[DirectionType] = mapped_column(
        sa.Enum(DirectionType, native_enum=False), nullable=False
    )
    reference_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )

    def __repr__(self) -> str:
        return f"<TransactionModel(id={self.id!s}, type={self.type!r}, amount={self.amount})>"
