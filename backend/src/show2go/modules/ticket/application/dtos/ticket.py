"""DTO билетов."""

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Literal, final
from uuid import UUID

if TYPE_CHECKING:
    from show2go.modules.ticket.application.dtos.event import EventDTO

# "rub" — оплата рублями; "showcash" — исторические билеты, оплаченные кэшбэком
Currency = Literal["rub", "showcash"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class TicketDTO:
    id: UUID
    event_id: UUID
    account_id: UUID
    qr_token: str
    price_paid: float
    currency: Currency
    buyer_first_name: str
    buyer_last_name: str
    buyer_email: str | None
    buyer_username: str | None
    scanned_by: str | None
    is_used: bool
    used_at: datetime | None
    is_refunded: bool = False
    refunded_at: datetime | None = None
    created_at: datetime
    tier_id: UUID | None = None
    tier_name: str | None = None
    event: "EventDTO | None" = None


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class PurchaseTicketDTO:
    event_id: UUID
    account_id: UUID
    tier_id: UUID
    use_showcash: bool = False  # применить ShowCash (кэшбэк) как скидку к цене в ₽


# Статус покупки: completed — билет выпущен; pending — ждёт оплаты на форме
# банка; failed/expired — заказ не состоялся (слот и ShowCash возвращены)
PurchaseStatus = Literal["completed", "pending", "failed", "expired"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class PurchaseResultDTO:
    status: PurchaseStatus
    ticket: TicketDTO | None = None      # есть при completed
    order_id: UUID | None = None         # есть при оплате через банк
    payment_url: str | None = None       # редирект на форму банка (при pending)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ScannerLinkDTO:
    id: UUID
    event_id: UUID
    organizer_id: UUID
    token: str
    name: str | None
    activated_at: datetime | None
    expires_at: datetime | None
    created_at: datetime
    is_active: bool
