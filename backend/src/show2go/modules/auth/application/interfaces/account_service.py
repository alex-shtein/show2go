"""Протокол HTTP-клиента account-service."""

from typing import Literal, Protocol
from uuid import UUID


class AccountServiceProtocol(Protocol):
    """Создаёт профиль в account-service после верификации email."""

    async def create_account(
        self,
        account_id: UUID,
        email: str,
        username: str,
        first_name: str,
        last_name: str,
        gender: Literal["m", "w"],
    ) -> None: ...

    async def is_username_taken(self, username: str) -> bool: ...
