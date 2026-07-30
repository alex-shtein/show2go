"""Протокол Unit of Work auth-service."""

from typing import Protocol

from show2go.modules.auth.application.interfaces.repositories import CredentialRepositoryProtocol


class UoWProtocol(Protocol):
    """Единица работы — управляет транзакцией и репозиториями."""

    credentials: CredentialRepositoryProtocol

    async def commit(self) -> None: ...
    async def rollback(self) -> None: ...
    async def __aenter__(self) -> "UoWProtocol": ...
    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None: ...
