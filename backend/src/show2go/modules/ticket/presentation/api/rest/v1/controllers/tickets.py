"""Контроллер билетов."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Controller, get, post
from litestar.exceptions import NotAuthorizedException
from litestar.connection import Request

from show2go.modules.ticket.application.dtos.ticket import PurchaseTicketDTO
from show2go.modules.ticket.application.use_cases.refund import (
    GetMyRefundRequestsUseCase,
    RequestRefundUseCase,
)
from show2go.modules.ticket.application.use_cases.ticket import (
    FinalizePurchaseUseCase,
    GetAccountTicketsUseCase,
    GetEventTicketsUseCase,
    PurchaseTicketUseCase,
)
from show2go.modules.ticket.presentation.api.rest.v1.schemas.requests.ticket import (
    PurchaseTicketRequest,
    RequestRefundRequest,
)
from show2go.modules.ticket.presentation.api.rest.v1.schemas.responses.ticket import (
    EventInfoResponse,
    PurchaseResultResponse,
    RefundPaymentInfoResponse,
    RefundRequestResponse,
    TicketResponse,
)


def _refund_to_response(dto) -> RefundRequestResponse:
    payment = None
    if dto.payment is not None:
        p = dto.payment
        payment = RefundPaymentInfoResponse(
            order_id=p.order_id,
            bank_order_id=p.bank_order_id,
            amount_rub=float(p.amount_rub),
            showcash_applied=float(p.showcash_applied),
            buyer_name=p.buyer_name,
            tier_name=p.tier_name,
            paid_at=p.paid_at,
        )
    return RefundRequestResponse(
        id=dto.id,
        ticket_id=dto.ticket_id,
        account_id=dto.account_id,
        amount_rub=float(dto.amount_rub),
        reason=dto.reason,
        status=dto.status,
        admin_comment=dto.admin_comment,
        event_title=dto.event_title,
        buyer_email=dto.buyer_email,
        resolved_at=dto.resolved_at,
        created_at=dto.created_at,
        payment=payment,
    )


def _require_account(request: Request) -> UUID:
    account_id = request.state.get("account_id", "")
    if not account_id:
        raise NotAuthorizedException("Требуется авторизация")
    return account_id if isinstance(account_id, UUID) else UUID(account_id)


def _dto_to_response(dto) -> TicketResponse:
    event_resp = None
    if dto.event is not None:
        e = dto.event
        event_resp = EventInfoResponse(
            id=e.id,
            title=e.title,
            starts_at=e.starts_at,
            city=e.city,
            venue_address=e.venue_address,
            status=e.status,
            poster_urls=e.poster_urls,
            cashback_percent=e.cashback_percent,
            categories=e.categories,
            age_restriction=e.age_restriction,
            tier_count=e.tier_count,
        )
    return TicketResponse(
        id=dto.id,
        event_id=dto.event_id,
        account_id=dto.account_id,
        qr_token=dto.qr_token,
        price_paid=dto.price_paid,
        currency=dto.currency,
        buyer_first_name=dto.buyer_first_name,
        buyer_last_name=dto.buyer_last_name,
        buyer_email=dto.buyer_email,
        buyer_username=dto.buyer_username,
        scanned_by=dto.scanned_by,
        is_used=dto.is_used,
        used_at=dto.used_at,
        is_refunded=dto.is_refunded,
        refunded_at=dto.refunded_at,
        created_at=dto.created_at,
        tier_id=dto.tier_id,
        tier_name=dto.tier_name,
        event=event_resp,
    )


class TicketsController(Controller):
    path = "/api/v1/tickets"

    @post("/")
    @inject
    async def purchase(
        self,
        request: Request,
        data: PurchaseTicketRequest,
        use_case: FromDishka[PurchaseTicketUseCase],
    ) -> PurchaseResultResponse:
        account_id = _require_account(request)
        dto = PurchaseTicketDTO(
            event_id=data.event_id,
            tier_id=data.tier_id,
            account_id=account_id,
            use_showcash=data.use_showcash,
        )
        result = await use_case.execute(dto)
        return PurchaseResultResponse(
            status=result.status,
            ticket=_dto_to_response(result.ticket) if result.ticket else None,
            order_id=result.order_id,
            payment_url=result.payment_url,
        )

    @get("/orders/{order_id:uuid}")
    @inject
    async def get_order_status(
        self,
        order_id: UUID,
        request: Request,
        use_case: FromDishka[FinalizePurchaseUseCase],
    ) -> PurchaseResultResponse:
        """Poll со страницы результата: доводит заказ (выпуск билета/компенсация)."""
        _require_account(request)
        result = await use_case.execute(order_id)
        return PurchaseResultResponse(
            status=result.status,
            ticket=_dto_to_response(result.ticket) if result.ticket else None,
            order_id=result.order_id,
            payment_url=result.payment_url,
        )

    @get("/me")
    @inject
    async def get_my_tickets(
        self,
        request: Request,
        use_case: FromDishka[GetAccountTicketsUseCase],
        limit: int = 20,
        offset: int = 0,
    ) -> list[TicketResponse]:
        account_id = _require_account(request)
        dtos = await use_case.execute(account_id, limit=limit, offset=offset)
        return [_dto_to_response(d) for d in dtos]

    @get("/by-event/{event_id:uuid}")
    @inject
    async def get_event_tickets(
        self,
        event_id: UUID,
        request: Request,
        use_case: FromDishka[GetEventTicketsUseCase],
    ) -> list[TicketResponse]:
        _require_account(request)
        dtos = await use_case.execute(event_id)
        return [_dto_to_response(d) for d in dtos]

    @get("/refund-requests/me")
    @inject
    async def get_my_refund_requests(
        self,
        request: Request,
        use_case: FromDishka[GetMyRefundRequestsUseCase],
    ) -> list[RefundRequestResponse]:
        account_id = _require_account(request)
        dtos = await use_case.execute(account_id)
        return [_refund_to_response(d) for d in dtos]

    @post("/{ticket_id:uuid}/refund-request")
    @inject
    async def request_refund(
        self,
        ticket_id: UUID,
        request: Request,
        data: RequestRefundRequest,
        use_case: FromDishka[RequestRefundUseCase],
    ) -> RefundRequestResponse:
        account_id = _require_account(request)
        dto = await use_case.execute(ticket_id, account_id, reason=data.reason)
        return _refund_to_response(dto)

