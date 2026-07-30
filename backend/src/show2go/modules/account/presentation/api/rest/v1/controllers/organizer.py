"""Контроллер профиля организатора."""

import dataclasses
from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Controller, Request, get, post
from litestar.status_codes import HTTP_200_OK, HTTP_201_CREATED

from show2go.modules.account.application.dtos.organizer import UpdateOrganizerDTO
from show2go.modules.account.application.dtos.organizer_request import CreateOrganizerRequestDTO
from show2go.modules.account.application.use_cases.organizer import (
    CreateOrganizerRequestUseCase,
    GetMyOrganizerRequestsUseCase,
    GetMyOrganizerUseCase,
    GetOrganizerPublicUseCase,
    UpdateOrganizerUseCase,
)
from show2go.modules.account.presentation.api.rest.v1.schemas.requests.organizer import (
    CreateOrganizerRequestBody,
    UpdateOrganizerBody,
)
from show2go.modules.account.presentation.api.rest.v1.schemas.responses.organizer import (
    OrganizerRequestResponse,
    OrganizerResponse,
    PublicOrganizerResponse,
)


class OrganizerController(Controller):
    """Управление профилем организатора."""

    path = "/organizers"
    tags = ["Organizers"]

    @get("/{account_id:uuid}", status_code=HTTP_200_OK)
    @inject
    async def get_organizer_public(
        self,
        account_id: UUID,
        use_case: FromDishka[GetOrganizerPublicUseCase],
    ) -> PublicOrganizerResponse:
        """Возвращает публичный профиль организатора (без авторизации)."""
        result = await use_case.execute(account_id=account_id)
        return PublicOrganizerResponse(**dataclasses.asdict(result))

    @get("/me", status_code=HTTP_200_OK)
    @inject
    async def get_my_organizer(
        self,
        request: Request,
        use_case: FromDishka[GetMyOrganizerUseCase],
    ) -> OrganizerResponse:
        """Возвращает профиль организатора текущего пользователя."""
        result = await use_case.execute(account_id=request.state.account_id)
        return OrganizerResponse(**dataclasses.asdict(result))

    @post("/me", status_code=HTTP_200_OK)
    @inject
    async def update_my_organizer(
        self,
        request: Request,
        data: UpdateOrganizerBody,
        use_case: FromDishka[UpdateOrganizerUseCase],
    ) -> OrganizerResponse:
        """Обновляет профиль организатора текущего пользователя."""
        dto = UpdateOrganizerDTO(
            brand_name=data.brand_name,
            inn=data.inn,
            description=data.description,
            logo_url=data.logo_url,
            website_url=data.website_url,
        )
        result = await use_case.execute(account_id=request.state.account_id, dto=dto)
        return OrganizerResponse(**dataclasses.asdict(result))

    @get("/me/requests", status_code=HTTP_200_OK)
    @inject
    async def get_my_requests(
        self,
        request: Request,
        use_case: FromDishka[GetMyOrganizerRequestsUseCase],
    ) -> list[OrganizerRequestResponse]:
        """Возвращает заявки текущего пользователя на статус организатора."""
        results = await use_case.execute(account_id=request.state.account_id)
        return [OrganizerRequestResponse(**dataclasses.asdict(r)) for r in results]

    @post("/requests", status_code=HTTP_201_CREATED)
    @inject
    async def create_request(
        self,
        request: Request,
        data: CreateOrganizerRequestBody,
        use_case: FromDishka[CreateOrganizerRequestUseCase],
    ) -> OrganizerRequestResponse:
        """Создаёт заявку на получение статуса организатора."""
        dto = CreateOrganizerRequestDTO(
            account_id=request.state.account_id,
            brand_name=data.brand_name,
            inn=data.inn,
            comment=data.comment,
            legal_name=data.legal_name,
            kpp=data.kpp,
            settlement_account=data.settlement_account,
            bik=data.bik,
            bank_name=data.bank_name,
        )
        result = await use_case.execute(dto)
        return OrganizerRequestResponse(**dataclasses.asdict(result))
