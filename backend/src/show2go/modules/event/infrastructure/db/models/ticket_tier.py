"""SQLAlchemy-модель тарифа билета."""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy import Boolean, DateTime, Index, Integer, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from show2go.modules.event.infrastructure.db.models import mapper_registry


@mapper_registry.mapped
class TicketTierModel:
    """Тариф билетов на событие."""

    __tablename__ = "ticket_tiers"
    __table_args__ = (
        Index("ix_ticket_tiers_event_id", "event_id"),
        {"schema": "events"},
    )

    def __init__(
        self,
        *,
        id: UUID,
        event_id: UUID,
        name: str,
        description: str,
        price: Decimal,
        total: int,
        left: int,
        is_open: bool = True,
        created_at: datetime | None = None,
    ) -> None:
        self.id = id
        self.event_id = event_id
        self.name = name
        self.description = description
        self.price = price
        self.total = total
        self.left = left
        self.is_open = is_open
        self.created_at = created_at or datetime.now(UTC)

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, nullable=False)
    event_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), sa.ForeignKey("events.events.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    price: Mapped[Decimal] = mapped_column(Numeric(precision=18, scale=2), nullable=False)
    total: Mapped[int] = mapped_column(Integer, nullable=False)
    left: Mapped[int] = mapped_column(Integer, nullable=False)
    is_open: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=sa.text("true"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )
