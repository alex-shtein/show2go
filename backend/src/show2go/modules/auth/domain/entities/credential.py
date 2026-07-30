"""Доменная сущность учётных данных."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import final
from uuid import UUID

from show2go.modules.auth.domain.exceptions import DomainValidationError
from show2go.modules.auth.domain.value_objects.consent import Consent


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class CredentialEntity:
    """Учётные данные пользователя — email, пароль, статус, роль."""

    id: UUID
    email: str
    hashed_password: str
    is_active: bool = True
    is_banned: bool = False
    is_organizer: bool = False
    role: str = "user"
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    consent: Consent | None = None

    def __post_init__(self) -> None:
        """Проверяет инварианты сущности."""
        if "@" not in self.email or self.email.startswith("@") or self.email.endswith("@"):
            raise DomainValidationError("Некорректный формат email")
        local, _, domain = self.email.partition("@")
        if not local or "." not in domain or domain.startswith(".") or domain.endswith("."):
            raise DomainValidationError("Некорректный формат email")
