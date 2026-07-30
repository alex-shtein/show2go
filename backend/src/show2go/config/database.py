"""Центральный провайдер БД: один engine и sessionmaker на весь процесс.

Модули строят свой UoW из того, что им нужно:
- auth/event/ticket/admin — из request-scoped AsyncSession;
- account/finance — из APP-scoped async_sessionmaker.
"""

from collections.abc import AsyncIterator

from dishka import Provider, Scope, provide
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from show2go.config.settings import Settings


class DatabaseProvider(Provider):
    """Единый источник engine / sessionmaker / session для всех модулей."""

    @provide(scope=Scope.APP)
    def get_engine(self, settings: Settings) -> AsyncEngine:
        return create_async_engine(settings.sqlalchemy_database_uri, echo=False)

    @provide(scope=Scope.APP)
    def get_session_factory(self, engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
        return async_sessionmaker(engine, expire_on_commit=False)

    @provide(scope=Scope.REQUEST)
    async def get_session(
        self, factory: async_sessionmaker[AsyncSession]
    ) -> AsyncIterator[AsyncSession]:
        async with factory() as session:
            yield session
