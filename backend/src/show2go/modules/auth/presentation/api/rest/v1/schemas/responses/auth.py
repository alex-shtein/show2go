"""Схемы ответов аутентификации."""

from uuid import UUID

from pydantic import BaseModel


class TokenResponse(BaseModel):
    """Токены доступа и обновления."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class VerifyResponse(BaseModel):
    """Ответ на верификацию JWT-токена (для api-gateway)."""

    account_id: UUID
    is_organizer: bool
    role: str = "user"
