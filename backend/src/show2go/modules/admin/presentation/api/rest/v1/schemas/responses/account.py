"""Ответы для аккаунтов."""

from uuid import UUID

from pydantic import BaseModel


class AccountResponse(BaseModel):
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
