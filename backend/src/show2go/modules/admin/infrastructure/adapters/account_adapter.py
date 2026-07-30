"""In-process адаптер account для admin.

Единственная реализация (без Protocol — нет второй реализации и не нужна).
is_organizer/role остаются дефолтными — admin мёржит их из credentials (auth)
в GetAllAccountsUseCase/GetAllAdminsUseCase.
"""

from typing import TYPE_CHECKING
from uuid import UUID

if TYPE_CHECKING:  # импорт только для типов: account.organizer тянет admin-адаптер (цикл)
    from show2go.modules.account.application.use_cases.organizer import GetMyOrganizerUseCase

from show2go.modules.account.application.exceptions import NotFoundError
from show2go.modules.account.application.use_cases.profile import (
    ActivateOrganizerUseCase,
    BanAccountUseCase,
    GetAllProfilesUseCase,
    GetProfilesByIdsUseCase,
    UnbanAccountUseCase,
)
from show2go.modules.admin.application.dtos.account import AccountDTO


def _to_info(p) -> AccountDTO:
    return AccountDTO(
        id=p.account_id,
        email=p.email,
        username=p.username or "",
        first_name=p.first_name or "",
        last_name=p.last_name or "",
        is_organizer=False,
        is_banned=p.is_banned,
        showcash_balance=float(p.showcash_balance or 0),
        created_at=p.created_at.isoformat() if p.created_at else "",
    )


class AdminAccountAdapter:
    """Транслирует account-данные для admin через use cases account."""

    def __init__(
        self,
        get_all: GetAllProfilesUseCase,
        get_by_ids: GetProfilesByIdsUseCase,
        ban: BanAccountUseCase,
        unban: UnbanAccountUseCase,
        activate_organizer: ActivateOrganizerUseCase,
        get_organizer: "GetMyOrganizerUseCase",
    ) -> None:
        self._get_all = get_all
        self._get_by_ids = get_by_ids
        self._ban = ban
        self._unban = unban
        self._activate_organizer = activate_organizer
        self._get_organizer = get_organizer

    async def has_fiscal_requisites(self, account_id: UUID) -> bool:
        """ИНН + наименование ЮЛ/ИП организатора — поставщик в чеке (теги 1226/1224)."""
        try:
            organizer = await self._get_organizer.execute(account_id)
        except NotFoundError:
            return False
        return bool(organizer.inn and organizer.legal_name)

    async def get_all_accounts(
        self, limit: int = 20, offset: int = 0, search: str | None = None
    ) -> list[AccountDTO]:
        profiles = await self._get_all.execute(limit=limit, offset=offset, search=search)
        return [_to_info(p) for p in profiles]

    async def get_accounts_by_ids(self, account_ids: list[UUID]) -> list[AccountDTO]:
        if not account_ids:
            return []
        profiles = await self._get_by_ids.execute(account_ids)
        return [_to_info(p) for p in profiles]

    async def ban(self, account_id: UUID) -> None:
        await self._ban.execute(account_id)

    async def unban(self, account_id: UUID) -> None:
        await self._unban.execute(account_id)

    async def activate_organizer(
        self,
        account_id: UUID,
        brand_name: str,
        inn: str | None,
        description: str | None,
        legal_name: str | None = None,
        kpp: str | None = None,
        settlement_account: str | None = None,
        bik: str | None = None,
        bank_name: str | None = None,
    ) -> None:
        await self._activate_organizer.execute(
            account_id=account_id,
            brand_name=brand_name,
            inn=inn,
            description=description,
            logo_url=None,
            website_url=None,
            legal_name=legal_name,
            kpp=kpp,
            settlement_account=settlement_account,
            bik=bik,
            bank_name=bank_name,
        )
