"""In-process адаптер account для саги покупки (единственная реализация, без Protocol)."""

from decimal import Decimal
from uuid import UUID

from show2go.modules.account.application.interfaces.uow import UoWProtocol as AccountUoW
from show2go.modules.ticket.application.dtos.agent_report import OrganizerPayoutInfoDTO
from show2go.modules.ticket.application.dtos.buyer import BuyerDTO
from show2go.modules.ticket.application.exceptions import NotFoundError


class TicketAccountAdapter:
    """Транслирует account-данные для ticket через account UoW (общая сессия)."""

    def __init__(self, uow: AccountUoW) -> None:
        self._uow = uow

    async def get_buyer_info(self, account_id: UUID) -> BuyerDTO:
        profile = await self._uow.profiles.get_by_id(account_id)
        if profile is None:
            raise NotFoundError("Аккаунт не найден")
        return BuyerDTO(
            first_name=profile.first_name,
            last_name=profile.last_name,
            email=profile.email,
            username=profile.username,
        )

    async def get_showcash_balance(self, account_id: UUID) -> Decimal:
        profile = await self._uow.profiles.get_by_id(account_id)
        if profile is None:
            raise NotFoundError("Аккаунт не найден")
        return Decimal(str(profile.showcash_balance))

    async def deduct_showcash(self, account_id: UUID, amount: Decimal) -> None:
        # Репозиторий сам бросает InsufficientFundsError при нехватке. Без commit.
        await self._uow.profiles.deduct_balance(account_id, amount)

    async def credit_showcash(self, account_id: UUID, amount: Decimal) -> None:
        await self._uow.profiles.credit_balance(account_id, amount)

    async def get_organizer_payout_info(self, account_id: UUID) -> "OrganizerPayoutInfoDTO | None":
        """Реквизиты организатора для отчёта агента (по account_id = event.organizer_id)."""
        organizer = await self._uow.organizers.get_by_account_id(account_id)
        if organizer is None:
            return None
        return OrganizerPayoutInfoDTO(
            account_id=account_id,
            brand_name=organizer.brand_name,
            legal_name=organizer.legal_name,
            inn=organizer.inn,
            kpp=organizer.kpp,
            settlement_account=organizer.settlement_account,
            bik=organizer.bik,
            bank_name=organizer.bank_name,
            has_requisites=organizer.has_payout_requisites,
        )
