"""SQLAlchemy-модель события."""

from datetime import UTC, datetime
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy import DateTime, Index, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from show2go.modules.event.domain.value_objects.enums import EventStatus, ModerationEventType, ModerationStatus
from show2go.modules.event.infrastructure.db.models import mapper_registry


@mapper_registry.mapped
class EventModel:
    """Событие, созданное организатором для продажи билетов."""

    __tablename__ = "events"
    __table_args__ = (
        Index("ix_events_organizer_id", "organizer_id"),
        Index("ix_events_city", "city"),
        Index("ix_events_starts_at", "starts_at"),
        Index("ix_events_status", "status"),
        Index("ix_events_moderation_status", "moderation_status"),
        {"schema": "events"},
    )

    def __init__(
        self,
        *,
        id: UUID,
        organizer_id: UUID,
        title: str,
        description: str,
        categories: list[str],
        venue_address: str,
        city: str,
        starts_at: datetime,
        status: EventStatus,
        moderation_status: ModerationStatus,
        moderation_type: ModerationEventType,
        created_at: datetime,
        poster_urls: list[str] | None = None,
        age_restriction: str | None = None,
        cashback_percent: int | None = None,
        pending_data: dict | None = None,
        reviewed_by: UUID | None = None,
        reviewed_at: datetime | None = None,
        rejection_reason: str | None = None,
    ) -> None:
        self.id = id
        self.organizer_id = organizer_id
        self.title = title
        self.description = description
        self.categories = categories
        self.poster_urls = poster_urls or []
        self.venue_address = venue_address
        self.city = city
        self.starts_at = starts_at
        self.status = status
        self.moderation_status = moderation_status
        self.moderation_type = moderation_type
        self.created_at = created_at
        self.age_restriction = age_restriction
        self.cashback_percent = cashback_percent
        self.pending_data = pending_data
        self.reviewed_by = reviewed_by
        self.reviewed_at = reviewed_at
        self.rejection_reason = rejection_reason

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, nullable=False)
    organizer_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    categories: Mapped[list] = mapped_column(JSONB, nullable=False, default=list, server_default="'[]'::jsonb")
    poster_urls: Mapped[list] = mapped_column(JSONB, nullable=False, default=list, server_default="'[]'::jsonb")
    age_restriction: Mapped[str | None] = mapped_column(String(10), nullable=True)
    cashback_percent: Mapped[int | None] = mapped_column(sa.Integer, nullable=True)
    venue_address: Mapped[str] = mapped_column(String(500), nullable=False)
    city: Mapped[str] = mapped_column(String(255), nullable=False)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[EventStatus] = mapped_column(
        sa.Enum(EventStatus, native_enum=False, schema="events", values_callable=lambda x: [e.value for e in x]),
        nullable=False,
    )
    moderation_status: Mapped[ModerationStatus] = mapped_column(
        sa.Enum(ModerationStatus, native_enum=False, schema="events", values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=ModerationStatus.PENDING_REVIEW,
        server_default=ModerationStatus.PENDING_REVIEW.value,
    )
    moderation_type: Mapped[ModerationEventType] = mapped_column(
        sa.Enum(ModerationEventType, native_enum=False, schema="events", values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=ModerationEventType.CREATE,
        server_default=ModerationEventType.CREATE.value,
    )
    pending_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    reviewed_by: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )
