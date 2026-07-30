"""Схемы ответов события."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel

from show2go.modules.event.domain.value_objects.enums import EventStatus, ModerationEventType, ModerationStatus


class TierResponse(BaseModel):
    id: UUID
    name: str
    description: str
    price: Decimal
    total: int
    left: int
    is_open: bool


class EventResponse(BaseModel):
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
    tiers: list[TierResponse]
    poster_urls: list[str]
    age_restriction: str | None
    cashback_percent: int | None
    pending_data: dict | None
    created_at: datetime
    reviewed_by: UUID | None = None
    reviewed_at: datetime | None = None
    rejection_reason: str | None = None
