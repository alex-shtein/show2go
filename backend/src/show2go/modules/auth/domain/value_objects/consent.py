"""Value object: согласие пользователя на юридические документы.

Фиксирует факт согласия при регистрации — когда и на какие версии
документов согласился пользователь (для доказуемости по 152-ФЗ).
"""

from dataclasses import dataclass
from datetime import datetime
from typing import final

# Текущие версии документов. Поднимать при изменении текста соглашения/политики,
# чтобы новые регистрации фиксировали актуальную редакцию.
CURRENT_TERMS_VERSION = "1.0"
CURRENT_PRIVACY_VERSION = "1.0"


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class Consent:
    """Зафиксированное согласие: момент и версии принятых документов."""

    consented_at: datetime
    terms_version: str
    privacy_version: str

    @classmethod
    def current(cls, *, consented_at: datetime) -> "Consent":
        """Создаёт согласие на текущие версии документов."""
        return cls(
            consented_at=consented_at,
            terms_version=CURRENT_TERMS_VERSION,
            privacy_version=CURRENT_PRIVACY_VERSION,
        )
