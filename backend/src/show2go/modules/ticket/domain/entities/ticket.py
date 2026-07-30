"""Доменная сущность билета."""

from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from typing import Literal, final
from uuid import UUID

from show2go.modules.ticket.domain.exceptions import TicketAlreadyUsedError, TicketRefundedError


# "rub" — оплата рублями; "showcash" — исторические билеты, оплаченные кэшбэком
Currency = Literal["rub", "showcash"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class TicketEntity:
    """Купленный билет на событие."""

    id: UUID
    event_id: UUID
    account_id: UUID
    qr_token: str
    price_paid: float
    currency: Currency
    buyer_first_name: str
    buyer_last_name: str
    buyer_email: str | None = None
    buyer_username: str | None = None
    scanned_by: str | None = None
    is_used: bool = False
    used_at: datetime | None = None
    is_refunded: bool = False
    refunded_at: datetime | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    tier_id: UUID | None = None
    tier_name: str | None = None

    def mark_used(self, scanned_by: str | None = None) -> "TicketEntity":
        if self.is_refunded:
            raise TicketRefundedError("Билет возвращён и недействителен")
        if self.is_used:
            raise TicketAlreadyUsedError("Билет уже использован")
        return replace(self, scanned_by=scanned_by, is_used=True, used_at=datetime.now(UTC))

    def mark_refunded(self) -> "TicketEntity":
        if self.is_used:
            raise TicketAlreadyUsedError("Использованный билет вернуть нельзя")
        if self.is_refunded:
            raise TicketRefundedError("Билет уже возвращён")
        return replace(self, is_refunded=True, refunded_at=datetime.now(UTC))
