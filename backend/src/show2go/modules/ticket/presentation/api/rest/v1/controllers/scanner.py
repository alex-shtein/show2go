"""Контроллер сканера билетов."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Controller, delete, get, post
from litestar.exceptions import HTTPException, NotAuthorizedException
from litestar.connection import Request

from show2go.modules.ticket.application.use_cases.scanner_link import (
    ActivateScannerLinkUseCase,
    CreateScannerLinkUseCase,
    DeactivateScannerLinkUseCase,
    ListScannerLinksUseCase,
    ScanWithSessionUseCase,
)
from show2go.modules.ticket.application.use_cases.ticket import ScanTicketUseCase
from show2go.modules.ticket.presentation.api.rest.v1.schemas.requests.ticket import (
    CreateScannerLinkRequest,
    ScanTicketRequest,
    ScanWithSessionRequest,
)
from show2go.modules.ticket.presentation.api.rest.v1.schemas.responses.ticket import ScannerLinkResponse, TicketResponse
from show2go.modules.ticket.presentation.api.rest.v1.controllers.tickets import _dto_to_response


def _require_organizer(request: Request) -> UUID:
    account_id = request.state.get("account_id", "")
    is_organizer = request.state.get("is_organizer", False)
    if not account_id or not is_organizer:
        raise NotAuthorizedException("Требуется роль организатора")
    return account_id if isinstance(account_id, UUID) else UUID(account_id)


def _link_to_response(dto) -> ScannerLinkResponse:
    return ScannerLinkResponse(
        id=dto.id,
        event_id=dto.event_id,
        organizer_id=dto.organizer_id,
        token=dto.token,
        name=dto.name,
        activated_at=dto.activated_at,
        expires_at=dto.expires_at,
        created_at=dto.created_at,
        is_active=dto.is_active,
    )


class OrganizerScannerController(Controller):
    """Эндпоинты сканера для организатора — JWT-защищены."""

    path = "/api/v1/scanner/events/{event_id:uuid}"

    @post("/scan")
    @inject
    async def scan(
        self,
        event_id: UUID,
        request: Request,
        data: ScanTicketRequest,
        use_case: FromDishka[ScanTicketUseCase],
    ) -> TicketResponse:
        _require_organizer(request)
        from show2go.modules.ticket.domain.exceptions import TicketAlreadyUsedError, TicketRefundedError, TicketWrongEventError
        try:
            result = await use_case.execute(qr_token=data.qr_token, event_id=event_id)
        except TicketWrongEventError as e:
            raise HTTPException(status_code=422, detail=str(e))
        except (TicketAlreadyUsedError, TicketRefundedError) as e:
            raise HTTPException(status_code=409, detail=str(e))
        return _dto_to_response(result)

    @post("/links")
    @inject
    async def create_link(
        self,
        event_id: UUID,
        request: Request,
        data: CreateScannerLinkRequest,
        use_case: FromDishka[CreateScannerLinkUseCase],
    ) -> ScannerLinkResponse:
        organizer_id = _require_organizer(request)
        dto = await use_case.execute(event_id=event_id, organizer_id=organizer_id, name=data.name)
        return _link_to_response(dto)

    @get("/links")
    @inject
    async def list_links(
        self,
        event_id: UUID,
        request: Request,
        use_case: FromDishka[ListScannerLinksUseCase],
    ) -> list[ScannerLinkResponse]:
        _require_organizer(request)
        dtos = await use_case.execute(event_id=event_id)
        return [_link_to_response(dto) for dto in dtos]

    @delete("/links/{link_id:uuid}", status_code=200)
    @inject
    async def deactivate_link(
        self,
        event_id: UUID,
        link_id: UUID,
        request: Request,
        use_case: FromDishka[DeactivateScannerLinkUseCase],
    ) -> ScannerLinkResponse:
        _require_organizer(request)
        dto = await use_case.execute(link_id=link_id, event_id=event_id)
        return _link_to_response(dto)


class PublicScannerController(Controller):
    """Публичные эндпоинты — доступны без JWT, только по токену делегатской ссылки."""

    path = "/api/v1/scanner/{token:str}"

    @post("/activate")
    @inject
    async def activate(
        self,
        token: str,
        use_case: FromDishka[ActivateScannerLinkUseCase],
    ) -> ScannerLinkResponse:
        from show2go.modules.ticket.domain.exceptions import ScannerLinkExpiredError

        try:
            dto = await use_case.execute(token=token)
        except ScannerLinkExpiredError as e:
            raise HTTPException(status_code=410, detail=str(e))
        return _link_to_response(dto)

    @post("/scan")
    @inject
    async def scan(
        self,
        token: str,
        data: ScanWithSessionRequest,
        use_case: FromDishka[ScanWithSessionUseCase],
    ) -> TicketResponse:
        from show2go.modules.ticket.domain.exceptions import (
            ScannerSessionInactiveError,
            TicketAlreadyUsedError,
            TicketRefundedError,
            TicketWrongEventError,
        )

        try:
            dto = await use_case.execute(token=token, qr_token=data.qr_token)
        except ScannerSessionInactiveError as e:
            raise HTTPException(status_code=403, detail=str(e))
        except TicketWrongEventError as e:
            raise HTTPException(status_code=422, detail=str(e))
        except (TicketAlreadyUsedError, TicketRefundedError) as e:
            raise HTTPException(status_code=409, detail=str(e))
        return _dto_to_response(dto)
