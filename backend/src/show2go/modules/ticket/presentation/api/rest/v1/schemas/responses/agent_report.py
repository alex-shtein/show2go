"""Ответы раздела «Выплаты» — отчёт агента (read-only, этап В)."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class AgentReportLineResponse(BaseModel):
    tier_id: Optional[UUID]
    tier_name: Optional[str]
    price: float
    sold: int
    refunded: int
    subtotal: float


class OrganizerPayoutInfoResponse(BaseModel):
    account_id: UUID
    brand_name: str
    legal_name: Optional[str]
    inn: Optional[str]
    kpp: Optional[str]
    settlement_account: Optional[str]
    bik: Optional[str]
    bank_name: Optional[str]
    has_requisites: bool


class AgentReportResponse(BaseModel):
    event_id: UUID
    event_title: str
    starts_at: datetime
    is_finished: bool
    lines: list[AgentReportLineResponse]
    gross_revenue: float
    commission_percent: float
    commission_amount: float
    to_pay: float
    total_sold: int
    total_refunded: int
    pending_refunds: int
    refunds_settled: bool
    organizer: Optional[OrganizerPayoutInfoResponse]


class PayoutEventSummaryResponse(BaseModel):
    event_id: UUID
    event_title: str
    starts_at: datetime
    is_finished: bool
    organizer_brand: Optional[str]
    gross_revenue: float
    to_pay: float
    total_sold: int
    pending_refunds: int
    refunds_settled: bool
    is_paid: bool
