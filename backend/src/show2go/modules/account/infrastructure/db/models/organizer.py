"""SQLAlchemy-модель профиля организатора."""

from datetime import UTC, datetime
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy import Boolean, DateTime, Index, String, Text, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from show2go.modules.account.infrastructure.db.models.base import Base


class OrganizerModel(Base):
    """Профиль организатора в схеме accounts."""

    __tablename__ = "organizers"
    __table_args__ = (
        Index("ix_accounts_organizers_account_id", "account_id", unique=True),
        {"schema": "accounts"},
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, nullable=False)
    account_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False, unique=True)
    brand_name: Mapped[str] = mapped_column(String(100), nullable=False)
    inn: Mapped[str | None] = mapped_column(String(20), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    logo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    website_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=sa.false()
    )
    # Платёжные реквизиты для выплат организатору (этап В)
    legal_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    kpp: Mapped[str | None] = mapped_column(String(9), nullable=True)
    settlement_account: Mapped[str | None] = mapped_column(String(20), nullable=True)
    bik: Mapped[str | None] = mapped_column(String(9), nullable=True)
    bank_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )

    def __repr__(self) -> str:
        return f"<OrganizerModel(id={self.id!s}, account_id={self.account_id!s})>"
