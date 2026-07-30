"""Отчёт агента и список прошедших событий для раздела «Выплаты» (этап В).

Раздел информационный: система считает, сколько причитается организатору
(выручка по полным ценам невозвращённых билетов минус комиссия 7%), но денег
не переводит и факт выплаты не хранит — менеджер платит вручную вне системы.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from typing import final
from uuid import UUID

from show2go.modules.ticket.application.dtos.agent_report import (
    AgentReportDTO,
    AgentReportLineDTO,
    PayoutEventSummaryDTO,
)
from show2go.modules.ticket.application.exceptions import NotFoundError
from show2go.modules.ticket.application.interfaces.uow import UnitOfWorkProtocol
from show2go.modules.ticket.infrastructure.adapters.account_adapter import TicketAccountAdapter
from show2go.modules.ticket.infrastructure.adapters.event_adapter import TicketEventAdapter

def _money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"))


def _totals(summary: list[dict]) -> tuple[list[AgentReportLineDTO], Decimal, int, int]:
    """Свод строк отчёта: выручка по полным ценам невозвращённых билетов."""
    lines: list[AgentReportLineDTO] = []
    gross = Decimal(0)
    total_sold = total_refunded = 0
    for row in summary:
        subtotal = _money(row["price"] * row["sold"])
        gross += subtotal
        total_sold += row["sold"]
        total_refunded += row["refunded"]
        lines.append(
            AgentReportLineDTO(
                tier_id=row["tier_id"],
                tier_name=row["tier_name"],
                price=row["price"],
                sold=row["sold"],
                refunded=row["refunded"],
                subtotal=subtotal,
            )
        )
    return lines, gross, total_sold, total_refunded


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetEventAgentReportUseCase:
    """Полный отчёт агента по одному событию."""

    _uow: UnitOfWorkProtocol
    _event_service: TicketEventAdapter
    _account_service: TicketAccountAdapter

    async def execute(self, event_id: UUID) -> AgentReportDTO:
        async with self._uow as uow:
            summary = await uow.tickets.get_event_sales_summary(event_id)
            pending = await uow.refund_requests.count_pending_by_event(event_id)

        events = await self._event_service.get_events_by_ids([event_id])
        if not events:
            raise NotFoundError("Событие не найдено")
        event = events[0]

        organizer = None
        if event.organizer_id is not None:
            organizer = await self._account_service.get_organizer_payout_info(event.organizer_id)

        commission_percent = await self._event_service.get_commission_percent()
        lines, gross, total_sold, total_refunded = _totals(summary)
        commission = _money(gross * commission_percent / Decimal(100))
        return AgentReportDTO(
            event_id=event.id,
            event_title=event.title,
            starts_at=event.starts_at,
            is_finished=event.starts_at < datetime.now(UTC),
            lines=lines,
            gross_revenue=gross,
            commission_percent=commission_percent,
            commission_amount=commission,
            to_pay=gross - commission,
            total_sold=total_sold,
            total_refunded=total_refunded,
            pending_refunds=pending,
            refunds_settled=pending == 0,
            organizer=organizer,
        )


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ListPayoutEventsUseCase:
    """Список событий с продажами для раздела «Выплаты» (по умолчанию — прошедшие)."""

    _uow: UnitOfWorkProtocol
    _event_service: TicketEventAdapter
    _account_service: TicketAccountAdapter

    async def execute(self, only_finished: bool = True) -> list[PayoutEventSummaryDTO]:
        async with self._uow as uow:
            event_ids = await uow.tickets.get_event_ids_with_sales()
            summaries = {eid: await uow.tickets.get_event_sales_summary(eid) for eid in event_ids}
            pendings = {eid: await uow.refund_requests.count_pending_by_event(eid) for eid in event_ids}
            paid_ids = await uow.payout_marks.get_paid_event_ids()

        if not event_ids:
            return []
        events = await self._event_service.get_events_by_ids(event_ids)
        commission_percent = await self._event_service.get_commission_percent()
        now = datetime.now(UTC)

        # бренд организатора — по одному разу на организатора
        brands: dict[UUID, str | None] = {}
        for e in events:
            if e.organizer_id and e.organizer_id not in brands:
                info = await self._account_service.get_organizer_payout_info(e.organizer_id)
                brands[e.organizer_id] = info.brand_name if info else None

        result: list[PayoutEventSummaryDTO] = []
        for event in events:
            is_finished = event.starts_at < now
            if only_finished and not is_finished:
                continue
            _, gross, total_sold, _ = _totals(summaries.get(event.id, []))
            commission = _money(gross * commission_percent / Decimal(100))
            pending = pendings.get(event.id, 0)
            result.append(
                PayoutEventSummaryDTO(
                    event_id=event.id,
                    event_title=event.title,
                    starts_at=event.starts_at,
                    is_finished=is_finished,
                    organizer_brand=brands.get(event.organizer_id) if event.organizer_id else None,
                    gross_revenue=gross,
                    to_pay=gross - commission,
                    total_sold=total_sold,
                    pending_refunds=pending,
                    refunds_settled=pending == 0,
                    is_paid=event.id in paid_ids,
                )
            )
        result.sort(key=lambda r: r.starts_at, reverse=True)
        return result


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class MarkPayoutPaidUseCase:
    """Отметить событие как выплаченное (памятка менеджера; денег не двигает)."""

    _uow: UnitOfWorkProtocol

    async def execute(self, event_id: UUID, account_id: UUID) -> None:
        async with self._uow as uow:
            await uow.payout_marks.mark(event_id, account_id)
            await uow.commit()


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class UnmarkPayoutPaidUseCase:
    """Снять отметку «выплачено» — вернуть событие в «Прошедшие»."""

    _uow: UnitOfWorkProtocol

    async def execute(self, event_id: UUID) -> None:
        async with self._uow as uow:
            await uow.payout_marks.unmark(event_id)
            await uow.commit()
