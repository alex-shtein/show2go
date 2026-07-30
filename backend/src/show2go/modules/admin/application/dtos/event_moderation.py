"""DTO модерации события для admin (граница с event-модулем)."""

from dataclasses import dataclass, field
from typing import final
from uuid import UUID


@final
@dataclass
class EventModerationDTO:
    id: UUID
    title: str
    organizer_id: UUID
    status: str
    moderation_status: str
    moderation_type: str = "create"
    description: str = ""
    categories: list = field(default_factory=list)
    city: str = ""
    venue_address: str = ""
    starts_at: str | None = None
    tiers: list = field(default_factory=list)
    poster_urls: list = field(default_factory=list)
    age_restriction: str | None = None
    cashback_percent: int | None = None
    pending_data: dict | None = None
    reviewed_by: str | None = None
    reviewed_at: str | None = None
    rejection_reason: str | None = None
