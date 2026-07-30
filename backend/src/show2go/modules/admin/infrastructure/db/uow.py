"""Unit of Work для admin-service."""

from sqlalchemy.ext.asyncio import AsyncSession

from show2go.modules.admin.infrastructure.db.repositories.organizer_request import OrganizerRequestRepository


class SqlAlchemyUnitOfWork:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def __aenter__(self) -> "SqlAlchemyUnitOfWork":
        self.organizer_requests = OrganizerRequestRepository(self._session)
        return self

    async def __aexit__(self, exc_type: object, *args: object) -> None:
        if exc_type:
            await self.rollback()

    async def commit(self) -> None:
        await self._session.commit()

    async def rollback(self) -> None:
        await self._session.rollback()
