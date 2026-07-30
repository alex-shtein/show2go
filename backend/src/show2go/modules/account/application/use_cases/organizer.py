"""Use cases организатора."""

from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import final
from uuid import UUID

import structlog

from show2go.modules.account.application.exceptions import AccountNotFoundError, NotFoundError

from show2go.modules.account.application.dtos.organizer import OrganizerDTO, PublicOrganizerDTO, UpdateOrganizerDTO
from show2go.modules.account.application.dtos.organizer_request import CreateOrganizerRequestDTO, OrganizerRequestDTO
from show2go.modules.account.application.interfaces.uow import UoWProtocol
from show2go.modules.account.infrastructure.adapters.admin_adapter import AccountAdminAdapter
from show2go.modules.account.domain.entities.organizer import OrganizerEntity

logger = structlog.get_logger(__name__)


def _to_dto(entity: OrganizerEntity) -> OrganizerDTO:
    return OrganizerDTO(
        id=entity.id,
        account_id=entity.account_id,
        brand_name=entity.brand_name,
        inn=entity.inn,
        legal_name=entity.legal_name,
        description=entity.description,
        logo_url=entity.logo_url,
        website_url=entity.website_url,
        is_verified=entity.is_verified,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetOrganizerPublicUseCase:
    """Возвращает публичный профиль организатора по account_id."""

    _uow: UoWProtocol

    async def execute(self, account_id: UUID) -> PublicOrganizerDTO:
        """Получает организатора и профиль, возвращает публичные данные."""
        async with self._uow as uow:
            organizer = await uow.organizers.get_by_account_id(account_id)
            if organizer is None:
                raise NotFoundError(f"Профиль организатора аккаунта {account_id} не найден")
            profile = await uow.profiles.get_by_id(account_id)
        return PublicOrganizerDTO(
            id=organizer.id,
            account_id=organizer.account_id,
            brand_name=organizer.brand_name,
            inn=organizer.inn,
            description=organizer.description,
            logo_url=organizer.logo_url,
            avatar_url=profile.avatar_url if profile else None,
            website_url=organizer.website_url,
            is_verified=organizer.is_verified,
            username=profile.username if profile else None,
            first_name=profile.first_name if profile else None,
            last_name=profile.last_name if profile else None,
            bio=profile.bio if profile else None,
            location=profile.location if profile else None,
            created_at=organizer.created_at,
        )


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetMyOrganizerUseCase:
    """Возвращает профиль организатора текущего пользователя."""

    _uow: UoWProtocol

    async def execute(self, account_id: UUID) -> OrganizerDTO:
        """Получает профиль организатора по account_id."""
        async with self._uow as uow:
            organizer = await uow.organizers.get_by_account_id(account_id)
        if organizer is None:
            raise NotFoundError(f"Профиль организатора аккаунта {account_id} не найден")
        return _to_dto(organizer)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class UpdateOrganizerUseCase:
    """Обновляет профиль организатора."""

    _uow: UoWProtocol

    async def execute(self, account_id: UUID, dto: UpdateOrganizerDTO) -> OrganizerDTO:
        """Находит и обновляет профиль организатора."""
        async with self._uow as uow:
            organizer = await uow.organizers.get_by_account_id(account_id)
            if organizer is None:
                raise NotFoundError(f"Профиль организатора аккаунта {account_id} не найден")
            updated = replace(
                organizer,
                brand_name=dto.brand_name if dto.brand_name is not None else organizer.brand_name,
                inn=dto.inn if dto.inn is not None else organizer.inn,
                description=dto.description if dto.description is not None else organizer.description,
                logo_url=dto.logo_url if dto.logo_url is not None else organizer.logo_url,
                website_url=dto.website_url if dto.website_url is not None else organizer.website_url,
                updated_at=datetime.now(UTC),
            )
            await uow.organizers.update(updated)
            await uow.commit()
        logger.info("organizer_updated", account_id=str(account_id))
        return _to_dto(updated)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetMyOrganizerRequestsUseCase:
    """Возвращает заявки пользователя из admin-service."""

    _admin_service: AccountAdminAdapter

    async def execute(self, account_id: UUID) -> list[OrganizerRequestDTO]:
        """Проксирует запрос в admin-service."""
        return await self._admin_service.get_my_organizer_requests(account_id)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class CreateOrganizerRequestUseCase:
    """Создаёт заявку на статус организатора через admin-service."""

    _admin_service: AccountAdminAdapter
    _uow: UoWProtocol

    async def execute(self, dto: CreateOrganizerRequestDTO) -> OrganizerRequestDTO:
        """Получает email аккаунта и проксирует создание заявки в admin-service."""
        async with self._uow as uow:
            profile = await uow.profiles.get_by_id(dto.account_id)
        email = profile.email if profile else None
        name = f"{profile.first_name} {profile.last_name}" if profile else None
        from dataclasses import replace as dataclass_replace
        enriched = dataclass_replace(dto, account_email=email, account_name=name)
        return await self._admin_service.create_organizer_request(enriched)
