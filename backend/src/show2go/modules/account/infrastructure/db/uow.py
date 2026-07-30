"""Unit of Work account-service."""

from dataclasses import dataclass, field
from typing import Self, final

from sqlalchemy.ext.asyncio import AsyncSession

from show2go.modules.account.infrastructure.db.repositories.organizer import PostgresOrganizerRepository
from show2go.modules.account.infrastructure.db.repositories.profile import PostgresProfileRepository


@final
@dataclass(slots=True, kw_only=True)
class SqlAlchemyUoW:
    """Unit of Work поверх центральной request-сессии (общей для всех модулей)."""

    _session: AsyncSession

    profiles: PostgresProfileRepository = field(init=False)
    organizers: PostgresOrganizerRepository = field(init=False)

    def __post_init__(self) -> None:
        self.profiles = PostgresProfileRepository(_session=self._session)
        self.organizers = PostgresOrganizerRepository(_session=self._session)

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, exc_type: type | None, *args: object) -> None:
        if exc_type is not None:
            await self._session.rollback()

    async def commit(self) -> None:
        """Фиксирует транзакцию."""
        await self._session.commit()

    async def rollback(self) -> None:
        """Откатывает транзакцию."""
        await self._session.rollback()
