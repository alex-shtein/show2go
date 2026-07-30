"""SQLAlchemy модель для отслеживания применённых транзакций (идемпотентность)."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from .base import Base


class AppliedTransactionModel(Base):
    """Отслеживает, какие транзакции уже применены к балансу."""

    __tablename__ = "applied_transactions"
    __table_args__ = {"schema": "accounts"}

    transaction_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True
    )
    account_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False, index=True)
    applied_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
