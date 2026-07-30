"""DTO профиля пользователя (входные команды)."""

from dataclasses import dataclass
from datetime import date
from typing import final
from uuid import UUID

from show2go.modules.account.domain.value_objects.enums import Gender


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class CreateProfileDTO:
    """Команда создания профиля (от auth-service после верификации email)."""

    account_id: UUID
    email: str
    username: str
    first_name: str
    last_name: str
    gender: Gender
    birth_date: date | None = None


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class UpdateProfileDTO:
    """Команда обновления профиля. None = поле не менять; clear_avatar=True = сбросить аватар."""

    first_name: str | None = None
    last_name: str | None = None
    username: str | None = None
    birth_date: date | None = None
    bio: str | None = None
    location: str | None = None
    avatar_url: str | None = None
    clear_avatar: bool = False
