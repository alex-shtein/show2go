"""Протокол платёжного шлюза (две реализации: Альфа-Банк и stub).

Двухстадийная модель: create_payment регистрирует заказ с холдом
(registerPreAuth), после оказания услуги — deposit (списание), при сбое —
reverse (отмена холда). refund — возврат уже списанных средств.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol, final
from uuid import UUID


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class PaymentInitResult:
    gateway_payment_id: str  # orderId банка
    payment_url: str         # платёжная форма для редиректа


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class FiscalReceiptDTO:
    """Фискальные данные позиции чека (54-ФЗ, агентская схема).

    Уходят банку **только** при регистрации заказа: чек касса пробивает на
    deposit, но берёт корзину из регистрации — после register изменить их нельзя.
    Позиция всегда одна (один билет), сумма — рублёвая часть (ShowCash — скидка).
    """

    item_name: str        # тег 1030, ≤128 символов
    amount: Decimal       # = сумме заказа, иначе банк отклонит корзину
    customer_email: str   # куда касса пришлёт чек покупателю
    supplier_name: str    # тег 1224 — организатор события (принципал)
    supplier_inn: str     # тег 1226


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class PaymentStatusResult:
    gateway_payment_id: str
    is_held: bool       # средства захолдированы (preAuth одобрен)
    is_completed: bool  # средства списаны (deposit прошёл)
    is_failed: bool     # отклонён / отменён / истёк


class PaymentGatewayProtocol(Protocol):
    async def create_payment(
        self, amount: Decimal, order_id: UUID, receipt: FiscalReceiptDTO
    ) -> PaymentInitResult:
        """Регистрирует заказ с холдом; order_id — наш externalId (идёт банку как orderNumber).

        receipt — корзина для фискализации, передаётся только здесь
        (в deposit/refund корзина не нужна, подтверждено Альфа-Банком).
        """
        ...

    async def get_payment_status(self, gateway_payment_id: str) -> PaymentStatusResult: ...

    async def deposit(self, gateway_payment_id: str, amount: Decimal) -> None:
        """Списывает захолдированную сумму (capture)."""
        ...

    async def reverse(self, gateway_payment_id: str) -> None:
        """Отменяет холд (до списания)."""
        ...

    async def refund(self, gateway_payment_id: str, amount: Decimal) -> None:
        """Возврат списанных средств (полный или частичный)."""
        ...
