"""Заглушка платёжного шлюза для разработки.

Имитирует двухстадийный флоу Альфа-Банка: платёж считается захолдированным
сразу, deposit/reverse/refund — no-op. payment_url ведёт на страницу результата,
как будто пользователь вернулся с платёжной формы.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import final
from uuid import UUID, uuid4

import structlog

from show2go.modules.finance.application.interfaces.payment import (
    FiscalReceiptDTO,
    PaymentInitResult,
    PaymentStatusResult,
)

logger = structlog.get_logger(__name__)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class StubPaymentGateway:
    _base_url: str

    async def create_payment(
        self, amount: Decimal, order_id: UUID, receipt: FiscalReceiptDTO
    ) -> PaymentInitResult:
        logger.info(
            "stub_payment_created",
            amount=str(amount),
            order_id=str(order_id),
            receipt_name=receipt.item_name,
            receipt_email=receipt.customer_email,
            supplier_inn=receipt.supplier_inn,
        )
        return PaymentInitResult(
            gateway_payment_id=str(uuid4()),
            payment_url=f"{self._base_url}/payment/result?order_id={order_id}",
        )

    async def get_payment_status(self, gateway_payment_id: str) -> PaymentStatusResult:
        return PaymentStatusResult(
            gateway_payment_id=gateway_payment_id,
            is_held=True,
            is_completed=False,
            is_failed=False,
        )

    async def deposit(self, gateway_payment_id: str, amount: Decimal) -> None:
        logger.info("stub_deposited", gateway_payment_id=gateway_payment_id, amount=str(amount))

    async def reverse(self, gateway_payment_id: str) -> None:
        logger.info("stub_reversed", gateway_payment_id=gateway_payment_id)

    async def refund(self, gateway_payment_id: str, amount: Decimal) -> None:
        logger.info("stub_refunded", gateway_payment_id=gateway_payment_id, amount=str(amount))
