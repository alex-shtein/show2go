"""Unit of Work event-service."""

from dataclasses import dataclass, field
from typing import Self, final

from sqlalchemy.ext.asyncio import AsyncSession

from show2go.modules.event.infrastructure.db.repositories.event import PostgresEventRepository
from show2go.modules.event.infrastructure.db.repositories.favorite import PostgresFavoriteRepository
from show2go.modules.event.infrastructure.db.repositories.platform_settings import PostgresPlatformSettingsRepository
from show2go.modules.event.infrastructure.db.repositories.ticket_tier import PostgresTicketTierRepository


@final
@dataclass(slots=True, kw_only=True)
class SqlAlchemyUoW:
    _session: AsyncSession

    events: PostgresEventRepository = field(init=False)
    tiers: PostgresTicketTierRepository = field(init=False)
    favorites: PostgresFavoriteRepository = field(init=False)
    platform_settings: PostgresPlatformSettingsRepository = field(init=False)

    def __post_init__(self) -> None:
        self.events = PostgresEventRepository(_session=self._session)
        self.tiers = PostgresTicketTierRepository(_session=self._session)
        self.favorites = PostgresFavoriteRepository(_session=self._session)
        self.platform_settings = PostgresPlatformSettingsRepository(_session=self._session)

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, exc_type: type | None, *_: object) -> None:
        if exc_type is not None:
            await self.rollback()

    async def commit(self) -> None:
        await self._session.commit()

    async def rollback(self) -> None:
        await self._session.rollback()
