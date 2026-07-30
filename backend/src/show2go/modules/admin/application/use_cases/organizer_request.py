"""Use cases для заявок организаторов."""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import final
from uuid import UUID

import structlog

from show2go.modules.admin.application.dtos.organizer_request import CreateOrganizerRequestDTO, OrganizerRequestDTO
from show2go.modules.admin.application.exceptions import ConflictError, NotFoundError
from show2go.modules.admin.application.interfaces.uow import UnitOfWorkProtocol
from show2go.modules.admin.domain.entities.organizer_request import OrganizerRequestEntity
from show2go.modules.admin.infrastructure.adapters.account_adapter import AdminAccountAdapter
from show2go.modules.admin.infrastructure.adapters.auth_adapter import AdminAuthAdapter
from show2go.modules.auth.application.interfaces.email import EmailServiceProtocol

logger = structlog.get_logger(__name__)


def _to_dto(entity: OrganizerRequestEntity) -> OrganizerRequestDTO:
    return OrganizerRequestDTO(
        id=entity.id,
        account_id=entity.account_id,
        brand_name=entity.brand_name,
        inn=entity.inn,
        description=entity.description,
        legal_name=entity.legal_name,
        kpp=entity.kpp,
        settlement_account=entity.settlement_account,
        bik=entity.bik,
        bank_name=entity.bank_name,
        status=entity.status,
        organizer_id=entity.organizer_id,
        admin_comment=entity.admin_comment,
        account_email=entity.account_email,
        account_name=entity.account_name,
        reviewed_at=entity.reviewed_at,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )


async def _send_approved_email(email_service: EmailServiceProtocol, to: str | None, brand_name: str) -> None:
    """Письмо об одобрении; сбой отправки не роняет операцию."""
    if not to:
        return
    try:
        await email_service.send_organizer_request_approved_email(to=to, brand_name=brand_name)
    except Exception as exc:
        logger.warning("organizer_request_email_failed", error=str(exc))


async def _send_rejected_email(email_service: EmailServiceProtocol, to: str | None, comment: str | None) -> None:
    """Письмо об отклонении; сбой отправки не роняет операцию."""
    if not to:
        return
    try:
        await email_service.send_organizer_request_rejected_email(to=to, comment=comment)
    except Exception as exc:
        logger.warning("organizer_request_email_failed", error=str(exc))


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetPendingRequestsUseCase:
    _uow: UnitOfWorkProtocol

    async def execute(
        self,
        status: str = "pending",
        limit: int = 20,
        offset: int = 0,
    ) -> list[OrganizerRequestDTO]:
        async with self._uow as uow:
            entities = await uow.organizer_requests.get_by_status(status, limit=limit, offset=offset)
            return [_to_dto(e) for e in entities]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetRequestsByAccountUseCase:
    _uow: UnitOfWorkProtocol

    async def execute(self, account_id: UUID) -> list[OrganizerRequestDTO]:
        async with self._uow as uow:
            entities = await uow.organizer_requests.get_by_account_id(account_id)
            return [_to_dto(e) for e in entities]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class CreateOrganizerRequestUseCase:
    _uow: UnitOfWorkProtocol

    async def execute(self, dto: CreateOrganizerRequestDTO) -> OrganizerRequestDTO:
        import uuid
        async with self._uow as uow:
            existing = await uow.organizer_requests.get_by_account_id(dto.account_id)
            active = [r for r in existing if r.status in ("pending", "approved")]
            if active:
                raise ConflictError("Заявка уже существует или аккаунт уже является организатором")
            entity = OrganizerRequestEntity(
                id=uuid.uuid4(),
                account_id=dto.account_id,
                brand_name=dto.brand_name,
                inn=dto.inn,
                description=dto.description,
                legal_name=dto.legal_name,
                kpp=dto.kpp,
                settlement_account=dto.settlement_account,
                bik=dto.bik,
                bank_name=dto.bank_name,
                account_email=dto.account_email,
                account_name=dto.account_name,
            )
            await uow.organizer_requests.save(entity)
            await uow.commit()
        logger.info("organizer_request_created", request_id=entity.id, account_id=dto.account_id)
        return _to_dto(entity)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ApproveOrganizerRequestUseCase:
    _uow: UnitOfWorkProtocol
    _account_service: AdminAccountAdapter
    _auth_service: AdminAuthAdapter
    _email_service: EmailServiceProtocol

    async def execute(self, request_id: UUID) -> OrganizerRequestDTO:
        import uuid
        async with self._uow as uow:
            entity = await uow.organizer_requests.get_by_id(request_id)
            if entity is None:
                raise NotFoundError("Заявка не найдена")
            if entity.status != "pending":
                raise ConflictError("Заявка уже рассмотрена")

            # Вызываем оба сервиса до коммита — если упадут, статус не испортится
            organizer_id = uuid.uuid4()
            await self._account_service.activate_organizer(
                account_id=entity.account_id,
                brand_name=entity.brand_name,
                inn=entity.inn,
                description=entity.description,
                legal_name=entity.legal_name,
                kpp=entity.kpp,
                settlement_account=entity.settlement_account,
                bik=entity.bik,
                bank_name=entity.bank_name,
            )
            await self._auth_service.set_organizer(
                credential_id=entity.account_id,
                is_organizer=True,
            )

            now = datetime.now(UTC)
            updated = OrganizerRequestEntity(
                id=entity.id,
                account_id=entity.account_id,
                brand_name=entity.brand_name,
                inn=entity.inn,
                description=entity.description,
                legal_name=entity.legal_name,
                kpp=entity.kpp,
                settlement_account=entity.settlement_account,
                bik=entity.bik,
                bank_name=entity.bank_name,
                status="approved",
                organizer_id=organizer_id,
                admin_comment=entity.admin_comment,
                account_email=entity.account_email,
                account_name=entity.account_name,
                reviewed_at=now,
                created_at=entity.created_at,
                updated_at=now,
            )
            await uow.organizer_requests.update(updated)
            await uow.commit()

        logger.info("organizer_request_approved", request_id=request_id)
        await _send_approved_email(self._email_service, to=entity.account_email, brand_name=entity.brand_name)
        return _to_dto(updated)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class RejectOrganizerRequestUseCase:
    _uow: UnitOfWorkProtocol
    _email_service: EmailServiceProtocol

    async def execute(self, request_id: UUID, admin_comment: str | None = None) -> OrganizerRequestDTO:
        async with self._uow as uow:
            entity = await uow.organizer_requests.get_by_id(request_id)
            if entity is None:
                raise NotFoundError("Заявка не найдена")
            if entity.status != "pending":
                raise ConflictError("Заявка уже рассмотрена")

            now = datetime.now(UTC)
            updated = OrganizerRequestEntity(
                id=entity.id,
                account_id=entity.account_id,
                brand_name=entity.brand_name,
                inn=entity.inn,
                description=entity.description,
                legal_name=entity.legal_name,
                kpp=entity.kpp,
                settlement_account=entity.settlement_account,
                bik=entity.bik,
                bank_name=entity.bank_name,
                status="rejected",
                organizer_id=None,
                admin_comment=admin_comment,
                account_email=entity.account_email,
                account_name=entity.account_name,
                reviewed_at=now,
                created_at=entity.created_at,
                updated_at=now,
            )
            await uow.organizer_requests.update(updated)
            await uow.commit()

        logger.info("organizer_request_rejected", request_id=request_id)
        await _send_rejected_email(self._email_service, to=entity.account_email, comment=admin_comment)
        return _to_dto(updated)
