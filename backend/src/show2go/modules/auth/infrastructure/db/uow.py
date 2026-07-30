"""Unit of Work auth-service."""

from dataclasses import dataclass, field
from types import TracebackType
from typing import final

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from show2go.modules.auth.application.interfaces.repositories import CredentialRepositoryProtocol
from show2go.modules.auth.infrastructure.db.repositories.credential import PostgresCredentialRepository

logger = structlog.get_logger(__name__)


@final
@dataclass(slots=True, kw_only=True)
class PostgresUoW:
    """Единица работы поверх AsyncSession."""

    _session: AsyncSession
    credentials: CredentialRepositoryProtocol = field(init=False)

    def __post_init__(self) -> None:
        """Инициализирует репозиторий с общей сессией."""
        self.credentials = PostgresCredentialRepository(_session=self._session)

    async def commit(self) -> None:
        """Фиксирует транзакцию."""
        await self._session.commit()
        logger.debug("transaction_committed")

    async def rollback(self) -> None:
        """Откатывает транзакцию."""
        await self._session.rollback()

    async def __aenter__(self) -> "PostgresUoW":
        """Возвращает себя как контекстный менеджер."""
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Откатывает транзакцию при исключении."""
        if exc_type is not None:
            await self.rollback()
            logger.warning("transaction_rolled_back", exc=str(exc_val))
