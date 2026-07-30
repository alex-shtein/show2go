"""In-process адаптер finance для саги покупки (единственная реализация, без Protocol)."""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from show2go.modules.finance.application.interfaces.uow import UoWProtocol as FinanceUoW
from show2go.modules.finance.domain.entities.payment_order import PaymentOrderEntity
from show2go.modules.finance.domain.entities.transaction import TransactionEntity
from show2go.modules.finance.domain.value_objects.enums import (
    CurrencyType,
    DirectionType,
    TransactionType,
)


class TicketFinanceAdapter:
    """Транслирует создание транзакции ticket → finance UoW (общая сессия)."""

    def __init__(self, uow: FinanceUoW) -> None:
        self._uow = uow

    # ── Платёжные заказы (эквайринг) ──────────────────────────────────────────

    async def save_order(self, order: PaymentOrderEntity) -> None:
        await self._uow.payment_orders.save(order)  # без commit

    async def update_order(self, order: PaymentOrderEntity) -> None:
        await self._uow.payment_orders.update(order)  # без commit

    async def get_order(self, order_id: UUID) -> PaymentOrderEntity | None:
        return await self._uow.payment_orders.get_by_id(order_id)

    async def get_order_for_update(self, order_id: UUID) -> PaymentOrderEntity | None:
        return await self._uow.payment_orders.get_by_id_for_update(order_id)

    async def get_order_by_ticket(self, ticket_id: UUID) -> PaymentOrderEntity | None:
        return await self._uow.payment_orders.get_by_ticket_id(ticket_id)

    async def get_order_by_ticket_for_update(self, ticket_id: UUID) -> PaymentOrderEntity | None:
        return await self._uow.payment_orders.get_by_ticket_id_for_update(ticket_id)

    async def get_expired_pending_orders(self, now: datetime, limit: int = 50) -> list[PaymentOrderEntity]:
        return await self._uow.payment_orders.get_expired_pending(now, limit)

    async def get_stale_held_orders(self, older_than: datetime, limit: int = 50) -> list[PaymentOrderEntity]:
        return await self._uow.payment_orders.get_stale_held(older_than, limit)

    async def get_due_cashback_orders(self, starts_before: datetime, limit: int = 100) -> list[PaymentOrderEntity]:
        return await self._uow.payment_orders.get_due_cashback(starts_before, limit)

    async def create_transaction(
        self,
        account_id: UUID,
        amount: float,
        currency: str,
        direction: str,
        reference_id: UUID,
        description: str,
        tx_type: str = "purchase",
    ) -> None:
        finance_currency = CurrencyType.SHOWCASH if currency == "showcash" else CurrencyType.RUB
        tx = TransactionEntity(
            id=uuid4(),
            account_id=account_id,
            type=TransactionType(tx_type),
            amount=Decimal(str(amount)),
            currency=finance_currency,
            direction=DirectionType(direction),
            description=description,
            reference_id=reference_id,
            created_at=datetime.now(UTC),
        )
        await self._uow.transactions.save(tx)  # без commit
