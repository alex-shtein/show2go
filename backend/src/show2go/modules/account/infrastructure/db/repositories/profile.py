"""Репозиторий профилей — реализация на SQLAlchemy."""

from dataclasses import dataclass
from decimal import Decimal
from typing import final
from uuid import UUID

import structlog
from datetime import UTC, datetime

from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from show2go.modules.account.application.exceptions import AccountNotFoundError, InsufficientFundsError

from show2go.modules.account.domain.entities.profile import ProfileEntity
from show2go.modules.account.infrastructure.db.mappers.profile import ProfileMapper
from show2go.modules.account.infrastructure.db.models.profile import ProfileModel
from show2go.modules.account.infrastructure.db.models.applied_transaction import AppliedTransactionModel

logger = structlog.get_logger(__name__)


@final
@dataclass(slots=True, kw_only=True)
class PostgresProfileRepository:
    """Читает и сохраняет профили через SQLAlchemy-сессию."""

    _session: AsyncSession

    async def get_by_id(self, account_id: UUID) -> ProfileEntity | None:
        """Возвращает профиль по ID."""
        model = await self._session.get(ProfileModel, account_id)
        return ProfileMapper.to_entity(model) if model else None

    async def get_by_email(self, email: str) -> ProfileEntity | None:
        """Возвращает профиль по email."""
        result = await self._session.execute(
            select(ProfileModel).where(ProfileModel.email == email)
        )
        model = result.scalar_one_or_none()
        return ProfileMapper.to_entity(model) if model else None

    async def get_by_username(self, username: str) -> ProfileEntity | None:
        """Возвращает профиль по username."""
        result = await self._session.execute(
            select(ProfileModel).where(ProfileModel.username == username)
        )
        model = result.scalar_one_or_none()
        return ProfileMapper.to_entity(model) if model else None

    async def get_all(
        self,
        limit: int = 20,
        offset: int = 0,
        search: str | None = None,
    ) -> list[ProfileEntity]:
        """Возвращает профили постранично с опциональным поиском по email/username."""
        query = select(ProfileModel).order_by(ProfileModel.created_at.desc())
        if search:
            pattern = f"%{search.lower()}%"
            query = query.where(
                or_(
                    func.lower(ProfileModel.email).like(pattern),
                    func.lower(ProfileModel.username).like(pattern),
                )
            )
        query = query.limit(limit).offset(offset)
        result = await self._session.execute(query)
        return [ProfileMapper.to_entity(m) for m in result.scalars().all()]

    async def get_by_ids(self, account_ids: list[UUID]) -> list[ProfileEntity]:
        if not account_ids:
            return []
        result = await self._session.execute(
            select(ProfileModel).where(ProfileModel.account_id.in_(account_ids))
        )
        return [ProfileMapper.to_entity(m) for m in result.scalars().all()]

    async def save(self, profile: ProfileEntity) -> None:
        """Сохраняет новый профиль."""
        self._session.add(ProfileMapper.to_model(profile))

    async def update(self, profile: ProfileEntity) -> None:
        """Обновляет существующий профиль."""
        model = await self._session.get(ProfileModel, profile.account_id)
        if model is None:
            return
        model.email = profile.email
        model.username = profile.username
        model.first_name = profile.first_name
        model.last_name = profile.last_name
        model.gender = profile.gender.value
        model.is_active = profile.is_active
        model.is_banned = profile.is_banned
        model.bio = profile.bio
        model.avatar_url = profile.avatar_url
        model.location = profile.location

    async def deduct_balance(self, account_id: UUID, showcash: Decimal) -> ProfileEntity:
        """Атомарно списывает ShowCash с блокировкой строки FOR UPDATE."""
        result = await self._session.execute(
            select(ProfileModel)
            .where(ProfileModel.account_id == account_id)
            .with_for_update()
        )
        model = result.scalar_one_or_none()
        if model is None:
            raise AccountNotFoundError(f"Профиль {account_id} не найден")
        if showcash > 0 and model.showcash_balance < showcash:
            raise InsufficientFundsError("Недостаточно ShowCash на балансе")
        model.showcash_balance -= showcash
        return ProfileMapper.to_entity(model)

    async def credit_balance(self, account_id: UUID, showcash: Decimal) -> ProfileEntity:
        """Атомарно зачисляет ShowCash с блокировкой строки FOR UPDATE."""
        result = await self._session.execute(
            select(ProfileModel)
            .where(ProfileModel.account_id == account_id)
            .with_for_update()
        )
        model = result.scalar_one_or_none()
        if model is None:
            raise AccountNotFoundError(f"Профиль {account_id} не найден")
        model.showcash_balance += showcash
        return ProfileMapper.to_entity(model)

    async def delete(self, account_id: UUID) -> None:
        """Удаляет профиль по ID."""
        await self._session.execute(
            delete(ProfileModel).where(ProfileModel.account_id == account_id)
        )

    async def is_transaction_applied(self, transaction_id: UUID) -> bool:
        """Проверяет, применялась ли уже эта транзакция."""
        result = await self._session.execute(
            select(AppliedTransactionModel).where(
                AppliedTransactionModel.transaction_id == transaction_id
            )
        )
        return result.scalar_one_or_none() is not None

    async def mark_transaction_applied(self, transaction_id: UUID, account_id: UUID) -> None:
        """Отмечает транзакцию как применённую."""
        self._session.add(
            AppliedTransactionModel(
                transaction_id=transaction_id,
                account_id=account_id,
                applied_at=datetime.now(UTC),
            )
        )
