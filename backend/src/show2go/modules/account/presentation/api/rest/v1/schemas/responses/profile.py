"""Схемы ответов профиля."""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel

from show2go.modules.account.domain.value_objects.enums import Gender


class ProfileResponse(BaseModel):
    """Данные профиля в ответе публичного API."""

    account_id: UUID
    email: str
    username: str
    first_name: str
    last_name: str
    gender: Gender
    birth_date: date | None
    is_active: bool
    is_banned: bool
    showcash_balance: Decimal
    bio: str | None
    avatar_url: str | None
    location: str | None
    created_at: datetime


class InternalProfileResponse(ProfileResponse):
    """Профиль для internal-эндпоинтов: добавляет is_organizer из таблицы organizers."""

    is_organizer: bool = False
