"""Схемы запросов избранного."""

from uuid import UUID

from pydantic import BaseModel


class AddFavoriteRequest(BaseModel):
    event_id: UUID


class CheckFavoritesRequest(BaseModel):
    event_ids: list[UUID]
