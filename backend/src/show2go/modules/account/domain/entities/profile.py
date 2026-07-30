"""Доменная сущность профиля пользователя."""

from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import final
from uuid import UUID

from show2go.modules.account.domain.exceptions import DomainValidationError

from show2go.modules.account.domain.value_objects.enums import Gender


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ProfileEntity:
    """Профиль пользователя — личные данные и баланс."""

    account_id: UUID
    email: str
    username: str
    first_name: str
    last_name: str
    gender: Gender
    birth_date: date | None = None
    is_active: bool = True
    is_banned: bool = False
    showcash_balance: Decimal = Decimal(0)
    bio: str | None = None
    avatar_url: str | None = None
    location: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        """Проверяет инварианты профиля."""
        if "@" not in self.email or self.email.startswith("@") or self.email.endswith("@"):
            raise DomainValidationError("Некорректный формат email")
        local, _, domain = self.email.partition("@")
        if not local or "." not in domain or domain.startswith(".") or domain.endswith("."):
            raise DomainValidationError("Некорректный формат email")
        if not 1 <= len(self.first_name) <= 100:
            raise DomainValidationError("Имя должно содержать от 1 до 100 символов")
        if not 1 <= len(self.last_name) <= 100:
            raise DomainValidationError("Фамилия должна содержать от 1 до 100 символов")
        if not 1 <= len(self.username) <= 50:
            raise DomainValidationError("@username должен содержать от 1 до 50 символов")
        if not self.username.replace("_", "").isalnum():
            raise DomainValidationError("@username может содержать только буквы, цифры и символ _")
        if self.username != self.username.lower():
            raise DomainValidationError("@username должен быть в нижнем регистре")
        if self.showcash_balance < 0:
            raise DomainValidationError("Баланс ShowCash не может быть отрицательным")
