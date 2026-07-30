"""Контроллер заявок организаторов."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Controller, get, post
from litestar.exceptions import HTTPException
from litestar.connection import Request
from litestar.status_codes import HTTP_403_FORBIDDEN

from show2go.modules.admin.application.use_cases.organizer_request import (
    ApproveOrganizerRequestUseCase,
    GetPendingRequestsUseCase,
    RejectOrganizerRequestUseCase,
)
from show2go.modules.admin.presentation.api.rest.v1.schemas.requests.organizer_request import RejectRequestBody
from show2go.modules.admin.presentation.api.rest.v1.schemas.responses.organizer_request import OrganizerRequestResponse


def _dto_to_response(dto) -> OrganizerRequestResponse:
    return OrganizerRequestResponse(
        id=dto.id,
        account_id=dto.account_id,
        brand_name=dto.brand_name,
        inn=dto.inn,
        description=dto.description,
        legal_name=dto.legal_name,
        kpp=dto.kpp,
        settlement_account=dto.settlement_account,
        bik=dto.bik,
        bank_name=dto.bank_name,
        status=dto.status,
        organizer_id=dto.organizer_id,
        admin_comment=dto.admin_comment,
        account_email=dto.account_email,
        account_name=dto.account_name,
        reviewed_at=dto.reviewed_at,
        created_at=dto.created_at,
        updated_at=dto.updated_at,
    )


class OrganizerRequestsController(Controller):
    path = "/api/v1/admin/organizer-requests"

    @get("/")
    @inject
    async def get_by_status(
        self,
        request: Request,
        use_case: FromDishka[GetPendingRequestsUseCase],
        status: str = "pending",
        limit: int = 20,
        offset: int = 0,
    ) -> list[OrganizerRequestResponse]:
        dtos = await use_case.execute(status=status, limit=limit, offset=offset)
        return [_dto_to_response(d) for d in dtos]

    @post("/{request_id:uuid}/approve")
    @inject
    async def approve(
        self,
        request_id: UUID,
        request: Request,
        use_case: FromDishka[ApproveOrganizerRequestUseCase],
    ) -> OrganizerRequestResponse:
        dto = await use_case.execute(request_id)
        return _dto_to_response(dto)

    @post("/{request_id:uuid}/reject")
    @inject
    async def reject(
        self,
        request_id: UUID,
        request: Request,
        data: RejectRequestBody,
        use_case: FromDishka[RejectOrganizerRequestUseCase],
    ) -> OrganizerRequestResponse:
        dto = await use_case.execute(request_id, admin_comment=data.admin_comment)
        return _dto_to_response(dto)
