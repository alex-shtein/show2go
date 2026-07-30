"""Доменная сущность события."""

from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from typing import final
from uuid import UUID

from show2go.modules.event.domain.exceptions import DomainValidationError

from show2go.modules.event.domain.value_objects.enums import EventStatus, ModerationEventType, ModerationStatus


class DomainEventError(Exception):
    """Нарушение бизнес-правила события."""


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class EventEntity:
    """Событие, созданное организатором для продажи билетов."""

    id: UUID
    organizer_id: UUID
    title: str
    description: str
    categories: list[str]
    venue_address: str
    city: str
    starts_at: datetime
    status: EventStatus
    moderation_status: ModerationStatus
    moderation_type: ModerationEventType
    poster_urls: list[str] = field(default_factory=list)
    age_restriction: str | None = None
    cashback_percent: int | None = None
    pending_data: dict | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    reviewed_by: UUID | None = None
    reviewed_at: datetime | None = None
    rejection_reason: str | None = None

    def __post_init__(self) -> None:
        if not 1 <= len(self.title) <= 255:
            raise DomainValidationError("Название должно содержать от 1 до 255 символов")

    def publish(self) -> "EventEntity":
        """Публикует событие — только при одобренной модерации."""
        if self.moderation_status != ModerationStatus.APPROVED:
            raise DomainEventError("Опубликовать можно только одобренное событие")
        return replace(self, status=EventStatus.PUBLISHED)

    def cancel(self) -> "EventEntity":
        """Отменяет событие — нельзя отменить уже завершённое или отменённое."""
        if self.status in (EventStatus.CANCELED, EventStatus.PASSED):
            raise DomainEventError("Нельзя отменить уже завершённое или отменённое событие")
        return replace(self, status=EventStatus.CANCELED)

    def approve_moderation(self) -> "EventEntity":
        """Одобряет событие: при UPDATE применяет pending_data к полям события."""
        if self.moderation_status != ModerationStatus.PENDING_REVIEW:
            raise DomainEventError("Одобрить можно только событие на рассмотрении")
        if self.moderation_type == ModerationEventType.UPDATE and self.pending_data:
            from datetime import datetime as _datetime
            p = self.pending_data
            return replace(
                self,
                moderation_status=ModerationStatus.APPROVED,
                pending_data=None,
                title=p.get("title", self.title),
                description=p.get("description", self.description),
                categories=p.get("categories", self.categories),
                venue_address=p.get("venue_address", self.venue_address),
                city=p.get("city", self.city),
                starts_at=_datetime.fromisoformat(p["starts_at"]) if "starts_at" in p else self.starts_at,
                poster_urls=p.get("poster_urls", self.poster_urls),
                age_restriction=p.get("age_restriction", self.age_restriction),
                cashback_percent=int(p["cashback_percent"]) if "cashback_percent" in p else self.cashback_percent,
            )
        return replace(self, moderation_status=ModerationStatus.APPROVED, pending_data=None)

    def reject_moderation(self) -> "EventEntity":
        """Отклоняет событие администратором."""
        if self.moderation_status != ModerationStatus.PENDING_REVIEW:
            raise DomainEventError("Отклонить можно только событие на рассмотрении")
        return replace(self, moderation_status=ModerationStatus.REJECTED)
