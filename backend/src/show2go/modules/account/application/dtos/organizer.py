"""DTO организатора."""

from dataclasses import dataclass
from datetime import datetime
from typing import final
from uuid import UUID


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class OrganizerDTO:
    """Данные организатора для передачи между слоями."""

    id: UUID
    account_id: UUID
    brand_name: str
    inn: str | None
    legal_name: str | None  # наименование ЮЛ/ИП — поставщик в фискальном чеке (тег 1224)
    description: str | None
    logo_url: str | None
    website_url: str | None
    is_verified: bool
    created_at: datetime
    updated_at: datetime


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class UpdateOrganizerDTO:
    """Команда обновления профиля организатора."""

    brand_name: str | None
    inn: str | None
    description: str | None
    logo_url: str | None
    website_url: str | None


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class PublicOrganizerDTO:
    """Публичные данные организатора с информацией профиля аккаунта."""

    id: UUID
    account_id: UUID
    brand_name: str
    inn: str | None
    description: str | None
    logo_url: str | None
    avatar_url: str | None
    website_url: str | None
    is_verified: bool
    username: str | None
    first_name: str | None
    last_name: str | None
    bio: str | None
    location: str | None
    created_at: datetime
