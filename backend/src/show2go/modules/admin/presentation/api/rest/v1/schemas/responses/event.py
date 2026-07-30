"""Ответы для событий."""

from uuid import UUID
from typing import Any

from pydantic import BaseModel


class EventModerationResponse(BaseModel):
    id: UUID
    title: str
    organizer_id: UUID
    status: str
    moderation_status: str
    moderation_type: str = "create"
    description: str = ""
    categories: list[str] = []
    city: str = ""
    venue_address: str = ""
    starts_at: str | None = None
    tiers: list[dict] = []
    poster_urls: list[str] = []
    age_restriction: str | None = None
    cashback_percent: int | None = None
    pending_data: dict[str, Any] | None = None
    reviewed_by: str | None = None
    reviewed_at: str | None = None
    rejection_reason: str | None = None
    reviewed_by_username: str | None = None


class CashbackResponse(BaseModel):
    cashback_percent: float


class CommissionResponse(BaseModel):
    commission_percent: float
