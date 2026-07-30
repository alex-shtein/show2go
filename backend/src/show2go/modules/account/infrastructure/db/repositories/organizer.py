"""Репозиторий организаторов — реализация на SQLAlchemy."""

from dataclasses import dataclass
from typing import final
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from show2go.modules.account.domain.entities.organizer import OrganizerEntity
from show2go.modules.account.infrastructure.db.mappers.organizer import OrganizerMapper
from show2go.modules.account.infrastructure.db.models.organizer import OrganizerModel


@final
@dataclass(slots=True, kw_only=True)
class PostgresOrganizerRepository:
    """Читает и сохраняет профили организаторов через SQLAlchemy-сессию."""

    _session: AsyncSession

    async def get_all_account_ids(self) -> frozenset[UUID]:
        """Возвращает account_id всех организаторов (для вычисления is_organizer)."""
        result = await self._session.execute(select(OrganizerModel.account_id))
        return frozenset(row[0] for row in result.all())

    async def get_by_account_id(self, account_id: UUID) -> OrganizerEntity | None:
        """Возвращает профиль организатора по account_id."""
        result = await self._session.execute(
            select(OrganizerModel).where(OrganizerModel.account_id == account_id)
        )
        model = result.scalar_one_or_none()
        return OrganizerMapper.to_entity(model) if model else None

    async def save(self, organizer: OrganizerEntity) -> None:
        """Сохраняет новый профиль организатора."""
        self._session.add(OrganizerMapper.to_model(organizer))

    async def update(self, organizer: OrganizerEntity) -> None:
        """Обновляет существующий профиль организатора."""
        result = await self._session.execute(
            select(OrganizerModel).where(OrganizerModel.id == organizer.id)
        )
        model = result.scalar_one_or_none()
        if model is None:
            return
        model.brand_name = organizer.brand_name
        model.inn = organizer.inn
        model.description = organizer.description
        model.logo_url = organizer.logo_url
        model.website_url = organizer.website_url
        model.is_verified = organizer.is_verified
        model.updated_at = organizer.updated_at

    async def delete_by_account_id(self, account_id: UUID) -> None:
        """Удаляет профиль организатора по account_id."""
        await self._session.execute(
            delete(OrganizerModel).where(OrganizerModel.account_id == account_id)
        )
