"""Платёжный заказ — связка «наш externalId ↔ заказ в банке».

Жизненный цикл: pending (ждёт оплаты на форме банка) → held (захолдирован,
билет выпускается) → completed (deposit прошёл) | failed (отклонён/ошибка)
| expired (протух неоплаченным). Компенсация слота/ShowCash — при failed/expired.
"""

from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Literal, final
from uuid import UUID

from show2go.modules.finance.domain.exceptions import DomainValidationError

PaymentOrderStatus = Literal["pending", "held", "completed", "failed", "expired", "refunded"]

_TRANSITIONS: dict[str, set[str]] = {
    "pending": {"held", "completed", "failed", "expired"},
    "held": {"completed", "failed"},
    "completed": {"refunded"},
    "failed": set(),
    "expired": set(),
    "refunded": set(),
}


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class PaymentOrderEntity:
    id: UUID                       # наш externalId — идёт банку как orderNumber
    account_id: UUID
    event_id: UUID
    tier_id: UUID
    amount_rub: Decimal            # к оплате картой (цена − showcash)
    showcash_applied: Decimal      # удержанный ShowCash (вернуть при провале)
    # Снапшоты на момент init — чтобы выпустить билет при finalize без походов в event
    event_title: str
    tier_name: str
    cashback_percent: Decimal
    status: PaymentOrderStatus = "pending"
    bank_order_id: str | None = None  # orderId банка
    ticket_id: UUID | None = None     # выпущенный билет (после held)
    expires_at: datetime | None = None
    # Отложенный кэшбэк: due = event_starts_at + N дней; credited_at != None — начислен
    event_starts_at: datetime | None = None
    cashback_credited_at: datetime | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        if self.amount_rub < 0:
            raise DomainValidationError("Сумма к оплате не может быть отрицательной")
        if self.showcash_applied < 0:
            raise DomainValidationError("Применённый ShowCash не может быть отрицательным")
        if self.amount_rub == 0 and self.showcash_applied == 0:
            raise DomainValidationError("Пустой платёжный заказ")

    def _transit(self, new_status: PaymentOrderStatus) -> "PaymentOrderEntity":
        if new_status not in _TRANSITIONS[self.status]:
            raise DomainValidationError(f"Недопустимый переход заказа: {self.status} → {new_status}")
        return replace(self, status=new_status)

    def attach_bank_order(self, bank_order_id: str) -> "PaymentOrderEntity":
        return replace(self, bank_order_id=bank_order_id)

    def hold(self, ticket_id: UUID) -> "PaymentOrderEntity":
        return replace(self._transit("held"), ticket_id=ticket_id)

    def complete(self) -> "PaymentOrderEntity":
        return self._transit("completed")

    def fail(self) -> "PaymentOrderEntity":
        return self._transit("failed")

    def expire(self) -> "PaymentOrderEntity":
        return self._transit("expired")

    def refund(self) -> "PaymentOrderEntity":
        return self._transit("refunded")

    def cashback_amount(self) -> Decimal:
        """Размер кэшбэка от рублёвой части (тот же расчёт, что при покупке)."""
        return (self.amount_rub * self.cashback_percent / Decimal(100)).quantize(Decimal("1"))

    def mark_cashback_credited(self, now: datetime) -> "PaymentOrderEntity":
        return replace(self, cashback_credited_at=now)

    def cashback_due(self, now: datetime, defer_days: int) -> bool:
        """Пора начислять: completed, ещё не начислен, прошло defer_days после события."""
        if self.status != "completed" or self.cashback_credited_at is not None:
            return False
        if self.event_starts_at is None or self.cashback_amount() <= 0:
            return False
        return now >= self.event_starts_at + timedelta(days=defer_days)

    def is_expired(self, now: datetime) -> bool:
        return self.status == "pending" and self.expires_at is not None and now >= self.expires_at
