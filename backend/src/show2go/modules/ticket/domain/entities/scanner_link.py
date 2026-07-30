"""Доменная сущность ссылки-сканера."""

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import final
from uuid import UUID

from show2go.modules.ticket.domain.exceptions import ScannerLinkAlreadyActivatedError, ScannerLinkExpiredError

SESSION_DURATION_HOURS = 3


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ScannerLinkEntity:
    """Одноразовая ссылка для сканирования билетов на событие."""

    id: UUID
    event_id: UUID
    organizer_id: UUID
    token: str
    name: str | None = None
    activated_at: datetime | None = None
    expires_at: datetime | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    @property
    def is_active(self) -> bool:
        return (
            self.activated_at is not None
            and self.expires_at is not None
            and datetime.now(UTC) < self.expires_at
        )

    def activate(self) -> "ScannerLinkEntity":
        now = datetime.now(UTC)
        if self.activated_at is not None:
            if self.expires_at is not None and now >= self.expires_at:
                raise ScannerLinkExpiredError("Сессия сканера истекла")
            # Сессия ещё активна — повторное открытие ссылки разрешено
            return self
        return ScannerLinkEntity(
            id=self.id,
            event_id=self.event_id,
            organizer_id=self.organizer_id,
            token=self.token,
            name=self.name,
            activated_at=now,
            expires_at=now + timedelta(hours=SESSION_DURATION_HOURS),
            created_at=self.created_at,
        )

    def deactivate(self) -> "ScannerLinkEntity":
        if not self.is_active:
            return self
        return ScannerLinkEntity(
            id=self.id,
            event_id=self.event_id,
            organizer_id=self.organizer_id,
            token=self.token,
            name=self.name,
            activated_at=self.activated_at,
            expires_at=datetime.now(UTC),
            created_at=self.created_at,
        )
