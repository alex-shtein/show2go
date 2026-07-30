"""Админ-контроллер модерации заявок на возврат (этап А2).

Живёт в модуле ticket (тут адаптеры саги возврата), но защищён admin_guard —
как заявки организаторов в admin-модуле.
"""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Controller, get, post

from show2go.config.security import admin_guard
from show2go.modules.ticket.application.use_cases.refund import (
    ConfirmRefundUseCase,
    ListRefundRequestsUseCase,
    RejectRefundUseCase,
)
from show2go.modules.ticket.presentation.api.rest.v1.controllers.tickets import _refund_to_response
from show2go.modules.ticket.presentation.api.rest.v1.schemas.requests.ticket import RejectRefundRequest
from show2go.modules.ticket.presentation.api.rest.v1.schemas.responses.ticket import RefundRequestResponse


class RefundAdminController(Controller):
    path = "/api/v1/admin/refund-requests"
    guards = [admin_guard]

    @get("/")
    @inject
    async def list_requests(
        self,
        use_case: FromDishka[ListRefundRequestsUseCase],
        status: str = "new",
        limit: int = 20,
        offset: int = 0,
    ) -> list[RefundRequestResponse]:
        dtos = await use_case.execute(status=status, limit=limit, offset=offset)
        return [_refund_to_response(d) for d in dtos]

    @post("/{request_id:uuid}/confirm")
    @inject
    async def confirm(
        self,
        request_id: UUID,
        use_case: FromDishka[ConfirmRefundUseCase],
    ) -> RefundRequestResponse:
        dto = await use_case.execute(request_id)
        return _refund_to_response(dto)

    @post("/{request_id:uuid}/reject")
    @inject
    async def reject(
        self,
        request_id: UUID,
        data: RejectRefundRequest,
        use_case: FromDishka[RejectRefundUseCase],
    ) -> RefundRequestResponse:
        dto = await use_case.execute(request_id, admin_comment=data.admin_comment)
        return _refund_to_response(dto)
