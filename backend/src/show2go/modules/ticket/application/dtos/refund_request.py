"""DTO заявок на возврат билета."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID


@dataclass(frozen=True, slots=True, kw_only=True)
class RefundPaymentInfoDTO:
    """Расшифровка платежа для админки: кто, сколько, когда, чем платил.

    order_id (= externalId = orderNumber банка) — по нему платёж ищется
    в ЛК Альфа-Банка; bank_order_id — orderId на стороне банка.
    """

    order_id: UUID | None            # None у showcash-only покупок (банка не было)
    bank_order_id: str | None
    amount_rub: Decimal
    showcash_applied: Decimal
    buyer_name: str | None
    tier_name: str | None
    paid_at: datetime | None         # дата покупки билета


@dataclass(frozen=True, slots=True, kw_only=True)
class RefundRequestDTO:
    id: UUID
    ticket_id: UUID
    account_id: UUID
    amount_rub: Decimal
    reason: str | None
    status: str
    admin_comment: str | None
    event_title: str | None
    buyer_email: str | None
    resolved_at: datetime | None
    created_at: datetime
    payment: RefundPaymentInfoDTO | None = None  # заполняется в админ-списке
