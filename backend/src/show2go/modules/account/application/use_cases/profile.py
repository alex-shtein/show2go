"""Use cases профиля пользователя."""

from dataclasses import dataclass, replace
from decimal import Decimal
from typing import final
from uuid import UUID

import structlog

from show2go.modules.account.application.exceptions import (
    AccountAlreadyExistsError,
    AccountNotFoundError,
    InsufficientFundsError,
    ValidationError,
)

from show2go.modules.account.application.dtos.profile import CreateProfileDTO, UpdateProfileDTO
from show2go.modules.account.application.interfaces.storage import StorageProtocol
from show2go.modules.account.application.interfaces.uow import UoWProtocol
from show2go.modules.account.domain.entities.profile import ProfileEntity

logger = structlog.get_logger(__name__)

_ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}
_AVATAR_MAX_BYTES = 5 * 1024 * 1024
_AVATAR_EXTENSIONS = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class CreateProfileUseCase:
    """Создаёт профиль пользователя (вызывается auth-service после верификации email)."""

    _uow: UoWProtocol

    async def execute(self, dto: CreateProfileDTO) -> ProfileEntity:
        """Создаёт профиль если не существует."""
        async with self._uow as uow:
            if await uow.profiles.get_by_id(dto.account_id) is not None:
                raise AccountAlreadyExistsError(f"Профиль {dto.account_id} уже существует")
            if await uow.profiles.get_by_username(dto.username) is not None:
                raise AccountAlreadyExistsError(
                    f"Username {dto.username!r} уже занят"
                )
            profile = ProfileEntity(
                account_id=dto.account_id,
                email=dto.email,
                username=dto.username,
                first_name=dto.first_name,
                last_name=dto.last_name,
                gender=dto.gender,
                birth_date=dto.birth_date,
            )
            await uow.profiles.save(profile)
            await uow.commit()
        logger.info("profile_created", account_id=str(dto.account_id))
        return profile


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetMeUseCase:
    """Возвращает профиль текущего пользователя."""

    _uow: UoWProtocol

    async def execute(self, account_id: UUID) -> ProfileEntity:
        """Получает профиль по ID."""
        async with self._uow as uow:
            profile = await uow.profiles.get_by_id(account_id)
        if profile is None:
            raise AccountNotFoundError(f"Профиль {account_id} не найден")
        return profile


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetProfileByIdUseCase:
    """Возвращает профиль по ID (для internal-эндпоинтов)."""

    _uow: UoWProtocol

    async def execute(self, account_id: UUID) -> ProfileEntity:
        """Получает профиль по ID."""
        async with self._uow as uow:
            profile = await uow.profiles.get_by_id(account_id)
        if profile is None:
            raise AccountNotFoundError(f"Профиль {account_id} не найден")
        return profile


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetAllProfilesUseCase:
    """Возвращает список всех профилей."""

    _uow: UoWProtocol

    async def execute(
        self,
        limit: int = 20,
        offset: int = 0,
        search: str | None = None,
    ) -> list[ProfileEntity]:
        """Возвращает профили постранично с опциональным поиском."""
        async with self._uow as uow:
            profiles = await uow.profiles.get_all(limit=limit, offset=offset, search=search)
        return list(profiles)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetProfilesByIdsUseCase:
    """Batch-загрузка профилей по списку ID."""

    _uow: UoWProtocol

    async def execute(self, account_ids: list[UUID]) -> list[ProfileEntity]:
        async with self._uow as uow:
            profiles = await uow.profiles.get_by_ids(account_ids)
        return list(profiles)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class UpdateMeUseCase:
    """Обновляет редактируемые поля профиля."""

    _uow: UoWProtocol

    async def execute(self, account_id: UUID, dto: UpdateProfileDTO) -> ProfileEntity:
        """Применяет патч к профилю."""
        async with self._uow as uow:
            profile = await uow.profiles.get_by_id(account_id)
            if profile is None:
                raise AccountNotFoundError(f"Профиль {account_id} не найден")
            updated = replace(
                profile,
                first_name=dto.first_name if dto.first_name is not None else profile.first_name,
                last_name=dto.last_name if dto.last_name is not None else profile.last_name,
                username=dto.username if dto.username is not None else profile.username,
                birth_date=dto.birth_date if dto.birth_date is not None else profile.birth_date,
                bio=dto.bio if dto.bio is not None else profile.bio,
                location=dto.location if dto.location is not None else profile.location,
                avatar_url=(
                    None if dto.clear_avatar
                    else (dto.avatar_url if dto.avatar_url is not None else profile.avatar_url)
                ),
            )
            await uow.profiles.update(updated)
            await uow.commit()
        logger.info("profile_updated", account_id=str(account_id))
        return updated


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class UploadAvatarUseCase:
    """Сохраняет аватар и обновляет avatar_url профиля."""

    _uow: UoWProtocol
    _storage: StorageProtocol

    async def execute(self, account_id: UUID, data: bytes, content_type: str) -> ProfileEntity:
        """Валидирует файл, сохраняет в хранилище, обновляет профиль."""
        from uuid import uuid4

        if content_type not in _ALLOWED_CONTENT_TYPES:
            raise ValidationError("Допустимые форматы: JPEG, PNG, WebP")
        if len(data) > _AVATAR_MAX_BYTES:
            raise ValidationError("Размер файла не должен превышать 5 МБ")

        ext = _AVATAR_EXTENSIONS[content_type]
        filename = f"avatars/{uuid4()}.{ext}"
        avatar_url = await self._storage.save(data, filename)

        update_uc = UpdateMeUseCase(_uow=self._uow)
        return await update_uc.execute(
            account_id=account_id,
            dto=UpdateProfileDTO(avatar_url=avatar_url),
        )


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class BanAccountUseCase:
    """Блокирует аккаунт."""

    _uow: UoWProtocol

    async def execute(self, account_id: UUID) -> ProfileEntity:
        """Устанавливает is_banned=True."""
        async with self._uow as uow:
            profile = await uow.profiles.get_by_id(account_id)
            if profile is None:
                raise AccountNotFoundError(f"Профиль {account_id} не найден")
            updated = replace(profile, is_banned=True)
            await uow.profiles.update(updated)
            await uow.commit()
        logger.info("account_banned", account_id=str(account_id))
        return updated


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class UnbanAccountUseCase:
    """Разблокирует аккаунт."""

    _uow: UoWProtocol

    async def execute(self, account_id: UUID) -> ProfileEntity:
        """Устанавливает is_banned=False."""
        async with self._uow as uow:
            profile = await uow.profiles.get_by_id(account_id)
            if profile is None:
                raise AccountNotFoundError(f"Профиль {account_id} не найден")
            updated = replace(profile, is_banned=False)
            await uow.profiles.update(updated)
            await uow.commit()
        logger.info("account_unbanned", account_id=str(account_id))
        return updated


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ActivateOrganizerUseCase:
    """Помечает аккаунт как организатора и создаёт профиль организатора."""

    _uow: UoWProtocol

    async def execute(
        self,
        account_id: UUID,
        brand_name: str,
        inn: str | None,
        description: str | None,
        logo_url: str | None,
        website_url: str | None,
        legal_name: str | None = None,
        kpp: str | None = None,
        settlement_account: str | None = None,
        bik: str | None = None,
        bank_name: str | None = None,
    ) -> ProfileEntity:
        """Создаёт OrganizerEntity и устанавливает is_organizer=True."""
        from datetime import UTC, datetime
        from uuid import uuid4
        from show2go.modules.account.domain.entities.organizer import OrganizerEntity

        async with self._uow as uow:
            profile = await uow.profiles.get_by_id(account_id)
            if profile is None:
                raise AccountNotFoundError(f"Профиль {account_id} не найден")
            now = datetime.now(UTC)
            organizer = OrganizerEntity(
                id=uuid4(),
                account_id=account_id,
                brand_name=brand_name,
                inn=inn,
                description=description,
                logo_url=logo_url,
                website_url=website_url,
                is_verified=True,
                legal_name=legal_name,
                kpp=kpp,
                settlement_account=settlement_account,
                bik=bik,
                bank_name=bank_name,
                created_at=now,
                updated_at=now,
            )
            await uow.organizers.save(organizer)
            await uow.commit()
        logger.info("organizer_activated", account_id=str(account_id))
        return profile




@final
@dataclass(frozen=True, slots=True, kw_only=True)
class DeductBalanceUseCase:
    """Атомарно списывает ShowCash с баланса аккаунта."""

    _uow: UoWProtocol

    async def execute(self, account_id: UUID, amount: Decimal) -> ProfileEntity:
        """Проверяет достаточность баланса ShowCash и списывает средства."""
        async with self._uow as uow:
            updated = await uow.profiles.deduct_balance(account_id, amount)
            await uow.commit()
        logger.info("balance_deducted", account_id=str(account_id), amount=str(amount))
        return updated


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class CreditBalanceUseCase:
    """Атомарно зачисляет ShowCash на баланс аккаунта (идемпотентно)."""

    _uow: UoWProtocol

    async def execute(
        self,
        account_id: UUID,
        amount: Decimal,
        transaction_id: UUID | None = None,
    ) -> ProfileEntity:
        """Зачисляет ShowCash на баланс. Если transaction_id передан — гарантирует идемпотентность."""
        async with self._uow as uow:
            if transaction_id:
                already_applied = await uow.profiles.is_transaction_applied(transaction_id)
                if already_applied:
                    profile = await uow.profiles.get_by_id(account_id)
                    if profile is None:
                        raise AccountNotFoundError(f"Профиль {account_id} не найден")
                    logger.info("balance_credit_idempotent", account_id=str(account_id), transaction_id=str(transaction_id))
                    return profile

            updated = await uow.profiles.credit_balance(account_id, amount)

            if transaction_id:
                await uow.profiles.mark_transaction_applied(transaction_id, account_id)

            await uow.commit()
        logger.info("balance_credited", account_id=str(account_id), amount=str(amount), transaction_id=str(transaction_id) if transaction_id else None)
        return updated
