"""Схемы запросов событий."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, field_validator

_MAX_TICKET_PRICE = Decimal("1000000")
_MAX_TICKETS_TOTAL = 1_000_000


class TierRequest(BaseModel):
    """Тариф при создании события."""

    name: str
    description: str = ""
    price: Decimal
    total: int

    @field_validator("price")
    @classmethod
    def price_valid(cls, v: Decimal) -> Decimal:
        if v < 0:
            raise ValueError("Цена тарифа не может быть отрицательной")
        if v > _MAX_TICKET_PRICE:
            raise ValueError(f"Цена тарифа не может превышать {_MAX_TICKET_PRICE:,} ₽")
        return v

    @field_validator("total")
    @classmethod
    def total_valid(cls, v: int) -> int:
        if v < 1:
            raise ValueError("Количество билетов должно быть не менее 1")
        if v > _MAX_TICKETS_TOTAL:
            raise ValueError(f"Количество билетов не может превышать {_MAX_TICKETS_TOTAL:,}")
        return v

    @field_validator("name")
    @classmethod
    def name_valid(cls, v: str) -> str:
        if not 1 <= len(v.strip()) <= 100:
            raise ValueError("Название тарифа должно быть от 1 до 100 символов")
        return v.strip()


class UpdateTierRequest(BaseModel):
    """Обновление существующего тарифа."""

    tier_id: UUID
    price: Decimal | None = None
    is_open: bool | None = None
    name: str | None = None
    description: str | None = None
    total: int | None = None

    @field_validator("price")
    @classmethod
    def price_valid(cls, v: Decimal | None) -> Decimal | None:
        if v is None:
            return v
        if v < 0:
            raise ValueError("Цена тарифа не может быть отрицательной")
        if v > _MAX_TICKET_PRICE:
            raise ValueError(f"Цена тарифа не может превышать {_MAX_TICKET_PRICE:,} ₽")
        return v

    @field_validator("name")
    @classmethod
    def name_valid(cls, v: str | None) -> str | None:
        if v is None:
            return v
        if not 1 <= len(v.strip()) <= 100:
            raise ValueError("Название тарифа должно быть от 1 до 100 символов")
        return v.strip()

    @field_validator("total")
    @classmethod
    def total_valid(cls, v: int | None) -> int | None:
        if v is None:
            return v
        if v < 1:
            raise ValueError("Количество билетов должно быть не менее 1")
        if v > _MAX_TICKETS_TOTAL:
            raise ValueError(f"Количество билетов не может превышать {_MAX_TICKETS_TOTAL:,}")
        return v


class CreateEventRequest(BaseModel):
    title: str
    description: str
    categories: list[str]
    venue_address: str
    city: str
    starts_at: datetime
    tiers: list[TierRequest]
    poster_urls: list[str]
    age_restriction: str | None = None

    @field_validator("poster_urls")
    @classmethod
    def poster_urls_not_empty(cls, v: list[str]) -> list[str]:
        if not v:
            raise ValueError("Необходимо добавить минимум одно фото события")
        return v

    @field_validator("tiers")
    @classmethod
    def tiers_not_empty(cls, v: list[TierRequest]) -> list[TierRequest]:
        if not v:
            raise ValueError("Событие должно иметь хотя бы один тариф")
        return v


class UpdateEventRequest(BaseModel):
    title: str | None = None
    description: str | None = None
    categories: list[str] | None = None
    venue_address: str | None = None
    city: str | None = None
    starts_at: datetime | None = None
    poster_urls: list[str] | None = None
    age_restriction: str | None = None
    tiers_to_add: list[TierRequest] = []
    tiers_to_update: list[UpdateTierRequest] = []
