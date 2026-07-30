"""Схемы ответов избранного."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class FavoriteResponse(BaseModel):
    id: UUID
    account_id: UUID
    event_id: UUID
    created_at: datetime
