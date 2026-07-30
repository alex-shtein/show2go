"""Админ-контроллер раздела «Выплаты» (этап В) — только чтение.

Показывает прошедшие события и сводку отчёта агента (продажи, возвраты,
комиссия, к выплате, реквизиты организатора). Денег не переводит и факт
выплаты не хранит — менеджер платит организатору вручную вне системы.
Живёт в модуле ticket (тут данные о продажах и возвратах), защищён admin_guard.
"""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Controller, Request, get, post
from litestar.exceptions import NotAuthorizedException
from litestar.status_codes import HTTP_204_NO_CONTENT

from show2go.config.security import admin_guard
from show2go.modules.ticket.application.dtos.agent_report import AgentReportDTO, PayoutEventSummaryDTO
from show2go.modules.ticket.application.use_cases.agent_report import (
    GetEventAgentReportUseCase,
    ListPayoutEventsUseCase,
    MarkPayoutPaidUseCase,
    UnmarkPayoutPaidUseCase,
)
from show2go.modules.ticket.presentation.api.rest.v1.schemas.responses.agent_report import (
    AgentReportLineResponse,
    AgentReportResponse,
    OrganizerPayoutInfoResponse,
    PayoutEventSummaryResponse,
)


def _report_to_response(dto: AgentReportDTO) -> AgentReportResponse:
    organizer = None
    if dto.organizer is not None:
        o = dto.organizer
        organizer = OrganizerPayoutInfoResponse(
            account_id=o.account_id,
            brand_name=o.brand_name,
            legal_name=o.legal_name,
            inn=o.inn,
            kpp=o.kpp,
            settlement_account=o.settlement_account,
            bik=o.bik,
            bank_name=o.bank_name,
            has_requisites=o.has_requisites,
        )
    return AgentReportResponse(
        event_id=dto.event_id,
        event_title=dto.event_title,
        starts_at=dto.starts_at,
        is_finished=dto.is_finished,
        lines=[
            AgentReportLineResponse(
                tier_id=line.tier_id,
                tier_name=line.tier_name,
                price=float(line.price),
                sold=line.sold,
                refunded=line.refunded,
                subtotal=float(line.subtotal),
            )
            for line in dto.lines
        ],
        gross_revenue=float(dto.gross_revenue),
        commission_percent=float(dto.commission_percent),
        commission_amount=float(dto.commission_amount),
        to_pay=float(dto.to_pay),
        total_sold=dto.total_sold,
        total_refunded=dto.total_refunded,
        pending_refunds=dto.pending_refunds,
        refunds_settled=dto.refunds_settled,
        organizer=organizer,
    )


def _summary_to_response(dto: PayoutEventSummaryDTO) -> PayoutEventSummaryResponse:
    return PayoutEventSummaryResponse(
        event_id=dto.event_id,
        event_title=dto.event_title,
        starts_at=dto.starts_at,
        is_finished=dto.is_finished,
        organizer_brand=dto.organizer_brand,
        gross_revenue=float(dto.gross_revenue),
        to_pay=float(dto.to_pay),
        total_sold=dto.total_sold,
        pending_refunds=dto.pending_refunds,
        refunds_settled=dto.refunds_settled,
        is_paid=dto.is_paid,
    )


def _require_admin(request: Request) -> UUID:
    account_id = request.state.get("account_id", "")
    if not account_id:
        raise NotAuthorizedException("Требуется авторизация")
    return account_id if isinstance(account_id, UUID) else UUID(account_id)


class PayoutsAdminController(Controller):
    path = "/api/v1/admin/payouts"
    guards = [admin_guard]

    @get("/events")
    @inject
    async def list_events(
        self,
        use_case: FromDishka[ListPayoutEventsUseCase],
        only_finished: bool = True,
    ) -> list[PayoutEventSummaryResponse]:
        """Список событий с продажами (по умолчанию — только прошедшие)."""
        dtos = await use_case.execute(only_finished=only_finished)
        return [_summary_to_response(d) for d in dtos]

    @get("/events/{event_id:uuid}/report")
    @inject
    async def event_report(
        self,
        event_id: UUID,
        use_case: FromDishka[GetEventAgentReportUseCase],
    ) -> AgentReportResponse:
        """Полный отчёт агента по событию."""
        dto = await use_case.execute(event_id)
        return _report_to_response(dto)

    @post("/events/{event_id:uuid}/mark-paid", status_code=HTTP_204_NO_CONTENT)
    @inject
    async def mark_paid(
        self,
        event_id: UUID,
        request: Request,
        use_case: FromDishka[MarkPayoutPaidUseCase],
    ) -> None:
        """Отметить событие выплаченным (памятка; денег не двигает)."""
        await use_case.execute(event_id, _require_admin(request))

    @post("/events/{event_id:uuid}/unmark-paid", status_code=HTTP_204_NO_CONTENT)
    @inject
    async def unmark_paid(
        self,
        event_id: UUID,
        request: Request,
        use_case: FromDishka[UnmarkPayoutPaidUseCase],
    ) -> None:
        """Снять отметку «выплачено»."""
        await use_case.execute(event_id)
