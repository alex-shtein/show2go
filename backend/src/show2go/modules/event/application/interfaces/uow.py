"""Протокол Unit of Work event-service."""

from typing import Protocol, Self

from show2go.modules.event.application.interfaces.repositories import (
    EventRepositoryProtocol,
)
from show2go.modules.event.infrastructure.db.repositories.favorite import (
    PostgresFavoriteRepository,
)
from show2go.modules.event.infrastructure.db.repositories.platform_settings import (
    PostgresPlatformSettingsRepository,
)
from show2go.modules.event.infrastructure.db.repositories.ticket_tier import (
    PostgresTicketTierRepository,
)


class UoWProtocol(Protocol):
    events: EventRepositoryProtocol
    tiers: PostgresTicketTierRepository
    # favorites и platform_settings — тонкий CRUD: конкретные репозитории (без доменного слоя/Protocol)
    favorites: PostgresFavoriteRepository
    platform_settings: PostgresPlatformSettingsRepository

    async def __aenter__(self) -> Self: ...
    async def __aexit__(self, *args: object) -> None: ...
    async def commit(self) -> None: ...
    async def rollback(self) -> None: ...
