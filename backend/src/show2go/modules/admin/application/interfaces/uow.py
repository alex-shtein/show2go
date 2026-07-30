"""UoW протокол admin-service."""

from typing import Protocol

from show2go.modules.admin.application.interfaces.repositories import OrganizerRequestRepositoryProtocol


class UnitOfWorkProtocol(Protocol):
    organizer_requests: OrganizerRequestRepositoryProtocol

    async def __aenter__(self) -> "UnitOfWorkProtocol": ...
    async def __aexit__(self, *args: object) -> None: ...
    async def commit(self) -> None: ...
    async def rollback(self) -> None: ...
