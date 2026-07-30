"""DTOs аутентификации."""

from dataclasses import dataclass
from typing import Literal
from uuid import UUID


@dataclass(frozen=True, slots=True, kw_only=True)
class RegisterDTO:
    """Данные для регистрации нового пользователя."""

    email: str
    password: str
    username: str
    first_name: str
    last_name: str
    gender: Literal["m", "w"]
    birth_date: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class LoginDTO:
    """Данные для входа."""

    email: str
    password: str


@dataclass(frozen=True, slots=True, kw_only=True)
class CredentialDTO:
    """Данные учётных данных для передачи между слоями."""

    id: UUID
    email: str
    is_active: bool
    is_banned: bool
    is_organizer: bool
    role: str = "user"
