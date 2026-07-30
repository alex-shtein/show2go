"""SQLAlchemy-модель избранного события."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import DateTime, Index, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from show2go.modules.event.infrastructure.db.models import mapper_registry


@mapper_registry.mapped
class FavoriteModel:
    """Связь пользователя с событием в избранном."""

    __tablename__ = "favorites"
    __table_args__ = (
        Index("ix_favorites_account_id", "account_id"),
        Index("ix_favorites_event_id", "event_id"),
        {"schema": "events"},
    )

    def __init__(self, *, id: UUID, account_id: UUID, event_id: UUID, created_at: datetime) -> None:
        self.id = id
        self.account_id = account_id
        self.event_id = event_id
        self.created_at = created_at

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, nullable=False)
    account_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    event_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )
