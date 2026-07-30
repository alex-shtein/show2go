"""Протокол Unit of Work account-service."""

from typing import Protocol, Self

from show2go.modules.account.application.interfaces.repositories import OrganizerRepositoryProtocol, ProfileRepositoryProtocol


class UoWProtocol(Protocol):
    """Unit of Work — управляет транзакцией и репозиториями."""

    profiles: ProfileRepositoryProtocol
    organizers: OrganizerRepositoryProtocol

    async def commit(self) -> None: ...
    async def rollback(self) -> None: ...
    async def __aenter__(self) -> Self: ...
    async def __aexit__(self, *args: object) -> None: ...
