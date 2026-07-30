"""Репозиторий учётных данных — реализация на SQLAlchemy."""

from dataclasses import dataclass
from typing import final
from uuid import UUID

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from show2go.modules.auth.domain.entities.credential import CredentialEntity
from show2go.modules.auth.infrastructure.db.mappers.credential import CredentialDbMapper
from show2go.modules.auth.infrastructure.db.models.credential import CredentialModel

logger = structlog.get_logger(__name__)


@final
@dataclass(slots=True, kw_only=True)
class PostgresCredentialRepository:
    """Читает и сохраняет учётные данные через SQLAlchemy-сессию."""

    _session: AsyncSession

    async def get_by_id(self, credential_id: UUID) -> CredentialEntity | None:
        """Возвращает учётные данные по идентификатору."""
        model = await self._session.get(CredentialModel, credential_id)
        return CredentialDbMapper.to_entity(model) if model else None

    async def get_by_email(self, email: str) -> CredentialEntity | None:
        """Возвращает учётные данные по email."""
        result = await self._session.execute(
            select(CredentialModel).where(CredentialModel.email == email)
        )
        model = result.scalar_one_or_none()
        return CredentialDbMapper.to_entity(model) if model else None

    async def get_all(self) -> list[CredentialEntity]:
        """Возвращает все учётные данные."""
        result = await self._session.execute(select(CredentialModel))
        return [CredentialDbMapper.to_entity(m) for m in result.scalars().all()]

    async def save(self, credential: CredentialEntity) -> None:
        """Сохраняет новые учётные данные."""
        self._session.add(CredentialDbMapper.to_model(credential))

    async def update(self, credential: CredentialEntity) -> None:
        """Обновляет существующие учётные данные."""
        model = await self._session.get(CredentialModel, credential.id)
        if model is None:
            return
        model.email = credential.email
        model.hashed_password = credential.hashed_password
        model.is_active = credential.is_active
        model.is_banned = credential.is_banned
        model.is_organizer = credential.is_organizer
        model.role = credential.role
