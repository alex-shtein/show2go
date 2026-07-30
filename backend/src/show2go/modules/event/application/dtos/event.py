"""DTO события."""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import final
from uuid import UUID

from show2go.modules.event.domain.value_objects.enums import EventStatus, ModerationEventType, ModerationStatus


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class TierDTO:
    """Данные тарифа билета для передачи между слоями."""

    id: UUID
    name: str
    description: str
    price: Decimal
    total: int
    left: int
    is_open: bool


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class CreateTierDTO:
    """Команда создания тарифа при создании/обновлении события."""

    name: str
    description: str
    price: Decimal
    total: int


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class UpdateTierDTO:
    """Команда обновления существующего тарифа."""

    tier_id: UUID
    price: Decimal | None = None
    is_open: bool | None = None
    name: str | None = None
    description: str | None = None
    total: int | None = None


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class EventDTO:
    """Данные события для передачи между слоями."""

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
    tiers: list[TierDTO]
    poster_urls: list[str]
    age_restriction: str | None
    cashback_percent: int | None
    pending_data: dict | None
    created_at: datetime
    reviewed_by: UUID | None = None
    reviewed_at: datetime | None = None
    rejection_reason: str | None = None


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class CreateEventDTO:
    """Команда создания нового события организатором."""

    organizer_id: UUID
    title: str
    description: str
    categories: list[str]
    venue_address: str
    city: str
    starts_at: datetime
    tiers: list[CreateTierDTO]
    poster_urls: list[str] = field(default_factory=list)
    age_restriction: str | None = None


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class UpdateEventDTO:
    """Команда частичного обновления черновика события."""

    title: str | None = None
    description: str | None = None
    categories: list[str] | None = None
    venue_address: str | None = None
    city: str | None = None
    starts_at: datetime | None = None
    poster_urls: list[str] | None = None
    age_restriction: str | None = None
    tiers_to_add: list[CreateTierDTO] = field(default_factory=list)
    tiers_to_update: list[UpdateTierDTO] = field(default_factory=list)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ReserveSlotResultDTO:
    """Результат резервирования слота билета."""

    title: str
    tier_id: UUID
    tier_name: str
    tier_price: Decimal
    cashback_percent: int | None
    tiers_left: int
