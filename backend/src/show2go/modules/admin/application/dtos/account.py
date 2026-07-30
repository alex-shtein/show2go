"""DTO аккаунта для admin (сводит данные account + auth на границе модулей)."""

from dataclasses import dataclass
from typing import final
from uuid import UUID


@final
@dataclass
class AccountDTO:
    id: UUID
    email: str
    username: str
    first_name: str
    last_name: str
    is_organizer: bool
    is_banned: bool
    showcash_balance: float
    created_at: str = ""
    role: str = "user"
