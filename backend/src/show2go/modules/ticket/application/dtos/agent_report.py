"""DTO отчёта агента по событию (этап В — выплаты организаторам).

Отчёт считает, сколько площадка должна перечислить организатору после мероприятия:
выручка по полным ценам невозвращённых билетов минус комиссия 7%.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID


@dataclass(frozen=True, slots=True, kw_only=True)
class AgentReportLineDTO:
    """Строка отчёта по одному тарифу/цене: продано, возвращено, сумма."""

    tier_id: UUID | None
    tier_name: str | None
    price: Decimal
    sold: int          # невозвращённые
    refunded: int
    subtotal: Decimal  # sold * price — идёт в выручку


@dataclass(frozen=True, slots=True, kw_only=True)
class OrganizerPayoutInfoDTO:
    """Реквизиты организатора для перевода (из профиля организатора)."""

    account_id: UUID
    brand_name: str
    legal_name: str | None
    inn: str | None
    kpp: str | None
    settlement_account: str | None
    bik: str | None
    bank_name: str | None
    has_requisites: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class AgentReportDTO:
    """Полный отчёт агента по событию."""

    event_id: UUID
    event_title: str
    starts_at: datetime
    is_finished: bool
    lines: list[AgentReportLineDTO]
    gross_revenue: Decimal      # Σ subtotal — выручка по полным ценам
    commission_percent: Decimal
    commission_amount: Decimal
    to_pay: Decimal             # gross_revenue - commission_amount
    total_sold: int
    total_refunded: int
    pending_refunds: int        # нерассмотренные заявки на возврат (справочно)
    refunds_settled: bool       # справочно: возвраты разобраны (нет заявок new)
    organizer: OrganizerPayoutInfoDTO | None


@dataclass(frozen=True, slots=True, kw_only=True)
class PayoutEventSummaryDTO:
    """Строка списка «Выплаты» — событие с итогом к выплате."""

    event_id: UUID
    event_title: str
    starts_at: datetime
    is_finished: bool
    organizer_brand: str | None
    gross_revenue: Decimal
    to_pay: Decimal
    total_sold: int
    pending_refunds: int
    refunds_settled: bool
    is_paid: bool          # менеджер отметил событие как выплаченное (памятка)
