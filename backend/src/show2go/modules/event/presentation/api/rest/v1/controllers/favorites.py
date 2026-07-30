"""Контроллер избранных событий."""

from uuid import UUID

import structlog
from dishka.integrations.litestar import FromDishka, inject
from litestar import Controller, Request, delete, get, post
from litestar.status_codes import HTTP_200_OK, HTTP_201_CREATED, HTTP_204_NO_CONTENT

from show2go.modules.event.application.use_cases.favorite import (
    AddFavoriteUseCase,
    CheckFavoritesUseCase,
    GetFavoriteEventsUseCase,
    GetFavoritesUseCase,
    RemoveFavoriteUseCase,
)
from show2go.modules.event.presentation.api.rest.v1.controllers.events import _require_account, _to_response
from show2go.modules.event.presentation.api.rest.v1.schemas.requests.favorite import (
    AddFavoriteRequest,
    CheckFavoritesRequest,
)
from show2go.modules.event.presentation.api.rest.v1.schemas.responses.event import EventResponse
from show2go.modules.event.presentation.api.rest.v1.schemas.responses.favorite import FavoriteResponse

logger = structlog.get_logger(__name__)


class FavoritesController(Controller):
    path = "/favorites"
    tags = ["Favorites"]

    @post("/", status_code=HTTP_201_CREATED)
    @inject
    async def add_favorite(
        self,
        request: Request,
        data: AddFavoriteRequest,
        use_case: FromDishka[AddFavoriteUseCase],
    ) -> FavoriteResponse:
        account = _require_account(request)
        result = await use_case.execute(account_id=account["account_id"], event_id=data.event_id)
        return FavoriteResponse(
            id=result.id,
            account_id=result.account_id,
            event_id=result.event_id,
            created_at=result.created_at,
        )

    @delete("/{event_id:uuid}", status_code=HTTP_204_NO_CONTENT)
    @inject
    async def remove_favorite(
        self,
        request: Request,
        event_id: UUID,
        use_case: FromDishka[RemoveFavoriteUseCase],
    ) -> None:
        account = _require_account(request)
        await use_case.execute(account_id=account["account_id"], event_id=event_id)

    @get("/", status_code=HTTP_200_OK)
    @inject
    async def get_favorites(
        self,
        request: Request,
        use_case: FromDishka[GetFavoritesUseCase],
    ) -> list[FavoriteResponse]:
        account = _require_account(request)
        results = await use_case.execute(account_id=account["account_id"])
        return [
            FavoriteResponse(id=f.id, account_id=f.account_id, event_id=f.event_id, created_at=f.created_at)
            for f in results
        ]

    @get("/events", status_code=HTTP_200_OK)
    @inject
    async def get_favorite_events(
        self,
        request: Request,
        use_case: FromDishka[GetFavoriteEventsUseCase],
        limit: int = 20,
        offset: int = 0,
    ) -> list[EventResponse]:
        account = _require_account(request)
        results = await use_case.execute(account_id=account["account_id"], limit=limit, offset=offset)
        return [_to_response(e) for e in results]

    @post("/check", status_code=HTTP_200_OK)
    @inject
    async def check_favorites(
        self,
        request: Request,
        data: CheckFavoritesRequest,
        use_case: FromDishka[CheckFavoritesUseCase],
    ) -> list[UUID]:
        account = _require_account(request)
        return await use_case.execute(account_id=account["account_id"], event_ids=data.event_ids)
