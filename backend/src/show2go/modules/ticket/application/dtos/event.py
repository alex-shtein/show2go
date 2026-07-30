"""DTO события и резервирования слота для ticket-модуля."""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import final
from uuid import UUID


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class SlotReservation:
    title: str
    tier_id: UUID
    tier_name: str
    tier_price: Decimal
    cashback_percent: float
    tiers_left: int
    # Данные для наименования в фискальном чеке (тег 1030) и реквизитов поставщика
    starts_at: datetime
    city: str
    venue_address: str
    organizer_id: UUID | None


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class EventDTO:
    id: UUID
    title: str
    starts_at: datetime
    city: str
    venue_address: str
    status: str
    poster_urls: list[str]
    cashback_percent: float
    categories: list[str] = field(default_factory=list)
    age_restriction: str | None = None
    tier_count: int = 1  # тариф показываем только когда есть из чего выбирать (>1)
    organizer_id: UUID | None = None  # = account_id организатора (для выплат)
