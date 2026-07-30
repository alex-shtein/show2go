"""Unit of Work finance-service."""

from dataclasses import dataclass, field
from typing import Self, final

from sqlalchemy.ext.asyncio import AsyncSession

from show2go.modules.finance.infrastructure.db.repositories.payment_order import PostgresPaymentOrderRepository
from show2go.modules.finance.infrastructure.db.repositories.transaction import PostgresTransactionRepository


@final
@dataclass(slots=True, kw_only=True)
class SqlAlchemyUoW:
    """Unit of Work поверх центральной request-сессии (общей для всех модулей)."""

    _session: AsyncSession

    transactions: PostgresTransactionRepository = field(init=False)
    payment_orders: PostgresPaymentOrderRepository = field(init=False)

    def __post_init__(self) -> None:
        self.transactions = PostgresTransactionRepository(_session=self._session)
        self.payment_orders = PostgresPaymentOrderRepository(_session=self._session)

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, exc_type: type | None, *args: object) -> None:
        if exc_type is not None:
            await self._session.rollback()

    async def commit(self) -> None:
        await self._session.commit()

    async def rollback(self) -> None:
        await self._session.rollback()
