"""Use cases для управления аккаунтами и ролями."""

from dataclasses import dataclass, replace
from typing import final
from uuid import UUID

import structlog

from show2go.modules.admin.application.dtos.account import AccountDTO
from show2go.modules.admin.application.exceptions import ValidationError
from show2go.modules.admin.infrastructure.adapters.account_adapter import AdminAccountAdapter
from show2go.modules.admin.infrastructure.adapters.auth_adapter import AdminAuthAdapter

logger = structlog.get_logger(__name__)

_VALID_ROLES = ("user", "admin", "superadmin")


def _merge_role_and_organizer(
    accounts: list[AccountDTO], credentials, *, default_role: str = "user"
) -> list[AccountDTO]:
    """Подставляет role/is_organizer из auth.credentials в AccountDTO из account.profiles.

    Данные физически в разных модулях (account.profiles vs auth.credentials),
    поэтому свод в одном месте — не лишняя индирекция, а единственная точка,
    где легко не забыть поле (см. историю с is_organizer).
    """
    role_map = {str(c.id): c.role for c in credentials}
    org_map = {str(c.id): c.is_organizer for c in credentials}
    return [
        replace(
            acc,
            role=role_map.get(str(acc.id), default_role),
            is_organizer=org_map.get(str(acc.id), False),
        )
        for acc in accounts
    ]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetAllAccountsUseCase:
    _account_service: AdminAccountAdapter
    _auth_service: AdminAuthAdapter

    async def execute(
        self,
        limit: int = 20,
        offset: int = 0,
        search: str | None = None,
    ) -> list[AccountDTO]:
        # Последовательно: в монолите оба адаптера делят одну request-сессию,
        # а AsyncSession не допускает конкурентных запросов (был asyncio.gather).
        accounts = await self._account_service.get_all_accounts(limit=limit, offset=offset, search=search)
        credentials = await self._auth_service.get_all_credentials()
        return _merge_role_and_organizer(accounts, credentials)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class BanAccountUseCase:
    _account_service: AdminAccountAdapter
    _auth_service: AdminAuthAdapter

    async def execute(self, account_id: UUID) -> None:
        await self._account_service.ban(account_id)
        await self._auth_service.set_banned(account_id, is_banned=True)
        logger.info("account_banned", account_id=account_id)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class UnbanAccountUseCase:
    _account_service: AdminAccountAdapter
    _auth_service: AdminAuthAdapter

    async def execute(self, account_id: UUID) -> None:
        await self._account_service.unban(account_id)
        await self._auth_service.set_banned(account_id, is_banned=False)
        logger.info("account_unbanned", account_id=account_id)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class SetRoleUseCase:
    _auth_service: AdminAuthAdapter

    async def execute(self, account_id: UUID, role: str) -> None:
        if role not in _VALID_ROLES:
            raise ValidationError(f"Недопустимая роль: {role}. Допустимые: {_VALID_ROLES}")
        await self._auth_service.set_role(account_id, role)
        logger.info("role_set", account_id=account_id, role=role)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetAllAdminsUseCase:
    """Возвращает аккаунты с ролью admin/superadmin, обогащённые ролью из auth-service."""

    _account_service: AdminAccountAdapter
    _auth_service: AdminAuthAdapter

    async def execute(self) -> list[AccountDTO]:
        credentials = await self._auth_service.get_all_credentials()
        admin_creds = [c for c in credentials if c.role in ("admin", "superadmin")]
        if not admin_creds:
            return []
        admin_ids = [c.id for c in admin_creds]
        accounts = await self._account_service.get_accounts_by_ids(admin_ids)
        return _merge_role_and_organizer(accounts, admin_creds, default_role="admin")
