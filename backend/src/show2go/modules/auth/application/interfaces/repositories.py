"""Протоколы репозиториев auth-service."""

from typing import Protocol
from uuid import UUID

from show2go.modules.auth.domain.entities.credential import CredentialEntity


class CredentialRepositoryProtocol(Protocol):
    """Репозиторий учётных данных."""

    async def get_by_id(self, credential_id: UUID) -> CredentialEntity | None: ...
    async def get_by_email(self, email: str) -> CredentialEntity | None: ...
    async def save(self, credential: CredentialEntity) -> None: ...
    async def update(self, credential: CredentialEntity) -> None: ...
