"""Ответы для билетов."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, computed_field


class EventInfoResponse(BaseModel):
    id: UUID
    title: str
    starts_at: datetime
    city: str
    venue_address: str
    status: str
    poster_urls: list[str]
    cashback_percent: float
    categories: list[str] = []
    age_restriction: str | None = None
    tier_count: int = 1  # 1 → тариф не показываем (выбора не было)


class TicketResponse(BaseModel):
    id: UUID
    event_id: UUID
    account_id: UUID
    qr_token: str
    price_paid: float
    currency: str
    buyer_first_name: str
    buyer_last_name: str
    buyer_email: Optional[str]
    buyer_username: Optional[str]
    scanned_by: Optional[str] = None
    is_used: bool
    used_at: Optional[datetime]
    is_refunded: bool = False
    refunded_at: Optional[datetime] = None
    created_at: datetime
    tier_id: Optional[UUID] = None
    tier_name: Optional[str] = None
    event: Optional[EventInfoResponse] = None


class ScannerLinkResponse(BaseModel):
    id: UUID
    event_id: UUID
    organizer_id: UUID
    token: str
    name: Optional[str] = None
    activated_at: Optional[datetime]
    expires_at: Optional[datetime]
    created_at: datetime
    is_active: bool


class PurchaseResultResponse(BaseModel):
    """Результат init/poll покупки: completed — билет; pending — редирект на оплату."""

    status: str  # completed | pending | failed | expired
    ticket: Optional[TicketResponse] = None
    order_id: Optional[UUID] = None
    payment_url: Optional[str] = None


class RefundPaymentInfoResponse(BaseModel):
    """Расшифровка платежа в админке (order_id = externalId для поиска в ЛК банка)."""

    order_id: Optional[UUID] = None
    bank_order_id: Optional[str] = None
    amount_rub: float
    showcash_applied: float
    buyer_name: Optional[str] = None
    tier_name: Optional[str] = None
    paid_at: Optional[datetime] = None


class RefundRequestResponse(BaseModel):
    id: UUID
    ticket_id: UUID
    account_id: UUID
    amount_rub: float
    reason: Optional[str] = None
    status: str  # new | confirmed | rejected
    admin_comment: Optional[str] = None
    event_title: Optional[str] = None
    buyer_email: Optional[str] = None
    resolved_at: Optional[datetime] = None
    created_at: datetime
    payment: Optional[RefundPaymentInfoResponse] = None  # только в админ-списке
