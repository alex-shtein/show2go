"""Репозиторий избранных событий — SQLAlchemy, напрямую с ORM-моделью (тонкий CRUD, без entity)."""

from dataclasses import dataclass
from typing import final
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from show2go.modules.event.infrastructure.db.models.favorite import FavoriteModel


@final
@dataclass(slots=True, kw_only=True)
class PostgresFavoriteRepository:
    _session: AsyncSession

    async def get_by_account(self, account_id: UUID) -> list[FavoriteModel]:
        result = await self._session.execute(
            select(FavoriteModel).where(FavoriteModel.account_id == account_id)
        )
        return list(result.scalars().all())

    async def get_event_ids_by_account(
        self, account_id: UUID, limit: int = 20, offset: int = 0
    ) -> list[UUID]:
        result = await self._session.execute(
            select(FavoriteModel.event_id)
            .where(FavoriteModel.account_id == account_id)
            .order_by(FavoriteModel.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())

    async def get_favorited_ids_among(
        self, account_id: UUID, event_ids: list[UUID]
    ) -> list[UUID]:
        """Из переданного списка вернуть только те id, что в избранном у аккаунта.
        Проверка по показанной странице — не выгружаем весь набор избранного."""
        if not event_ids:
            return []
        result = await self._session.execute(
            select(FavoriteModel.event_id).where(
                FavoriteModel.account_id == account_id,
                FavoriteModel.event_id.in_(event_ids),
            )
        )
        return list(result.scalars().all())

    async def get_by_account_and_event(
        self, account_id: UUID, event_id: UUID
    ) -> FavoriteModel | None:
        result = await self._session.execute(
            select(FavoriteModel).where(
                FavoriteModel.account_id == account_id,
                FavoriteModel.event_id == event_id,
            )
        )
        return result.scalar_one_or_none()

    async def save(self, favorite: FavoriteModel) -> None:
        self._session.add(favorite)

    async def delete(self, favorite_id: UUID) -> None:
        await self._session.execute(delete(FavoriteModel).where(FavoriteModel.id == favorite_id))

    async def delete_by_account_id(self, account_id: UUID) -> None:
        await self._session.execute(
            delete(FavoriteModel).where(FavoriteModel.account_id == account_id)
        )
