"""UoW протокол ticket-service."""

from typing import Protocol

from show2go.modules.ticket.application.interfaces.repositories import (
    RefundRequestRepositoryProtocol,
    ScannerLinkRepositoryProtocol,
    TicketRepositoryProtocol,
)
from show2go.modules.ticket.infrastructure.db.repositories.payout_mark import PayoutMarkRepository


class UnitOfWorkProtocol(Protocol):
    tickets: TicketRepositoryProtocol
    scanner_links: ScannerLinkRepositoryProtocol
    refund_requests: RefundRequestRepositoryProtocol
    payout_marks: PayoutMarkRepository  # тонкий CRUD — конкретный репозиторий

    async def __aenter__(self) -> "UnitOfWorkProtocol": ...
    async def __aexit__(self, *args: object) -> None: ...
    async def commit(self) -> None: ...
    async def rollback(self) -> None: ...
