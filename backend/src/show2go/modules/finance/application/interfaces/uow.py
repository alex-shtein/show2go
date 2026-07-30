"""Протокол Unit of Work finance-service."""

from typing import Protocol, Self

from show2go.modules.finance.application.interfaces.repositories import (
    PaymentOrderRepositoryProtocol,
    TransactionRepositoryProtocol,
)


class UoWProtocol(Protocol):
    transactions: TransactionRepositoryProtocol
    payment_orders: PaymentOrderRepositoryProtocol

    async def commit(self) -> None: ...
    async def rollback(self) -> None: ...
    async def __aenter__(self) -> Self: ...
    async def __aexit__(self, *args: object) -> None: ...
