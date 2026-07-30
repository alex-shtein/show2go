"""Схемы запросов профиля."""

from datetime import date

from pydantic import BaseModel, Field

from show2go.modules.account.domain.value_objects.enums import Gender


class UpdateProfileBody(BaseModel):
    """Тело запроса на обновление профиля."""

    first_name: str | None = Field(None, min_length=1, max_length=100)
    last_name: str | None = Field(None, min_length=1, max_length=100)
    username: str | None = Field(None, min_length=1, max_length=50)
    birth_date: date | None = None
    bio: str | None = None
    location: str | None = Field(None, max_length=255)
    clear_avatar: bool = False
