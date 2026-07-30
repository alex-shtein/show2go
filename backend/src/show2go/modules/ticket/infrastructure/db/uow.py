"""Unit of Work для ticket-service."""

from sqlalchemy.ext.asyncio import AsyncSession

from show2go.modules.ticket.infrastructure.db.repositories.payout_mark import PayoutMarkRepository
from show2go.modules.ticket.infrastructure.db.repositories.refund_request import RefundRequestRepository
from show2go.modules.ticket.infrastructure.db.repositories.scanner_link import ScannerLinkRepository
from show2go.modules.ticket.infrastructure.db.repositories.ticket import TicketRepository


class SqlAlchemyUnitOfWork:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def __aenter__(self) -> "SqlAlchemyUnitOfWork":
        self.tickets = TicketRepository(self._session)
        self.scanner_links = ScannerLinkRepository(self._session)
        self.refund_requests = RefundRequestRepository(self._session)
        self.payout_marks = PayoutMarkRepository(self._session)
        return self

    async def __aexit__(self, exc_type: object, *args: object) -> None:
        if exc_type:
            await self.rollback()

    async def commit(self) -> None:
        await self._session.commit()

    async def rollback(self) -> None:
        await self._session.rollback()
