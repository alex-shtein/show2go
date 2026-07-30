"""Контроллер событий."""

import uuid as _uuid
from pathlib import Path
from uuid import UUID

import structlog
from dishka.integrations.litestar import FromDishka, inject
from litestar import Controller, Request, delete, get, patch, post
from litestar.datastructures import UploadFile
from litestar.di import Provide
from litestar.enums import RequestEncodingType
from litestar.params import Body
from litestar.status_codes import HTTP_200_OK, HTTP_201_CREATED, HTTP_204_NO_CONTENT

from show2go.modules.event.application.dtos.event import CreateEventDTO, CreateTierDTO, UpdateEventDTO, UpdateTierDTO
from show2go.modules.event.application.use_cases.event import (
    CountEventsUseCase,
    CreateEventUseCase,
    DeleteEventUseCase,
    GetEventUseCase,
    GetEventsByIdsUseCase,
    GetEventsUseCase,
    GetOrganizerEventsUseCase,
    PublishEventUseCase,
    UpdateEventUseCase,
)
from show2go.modules.event.presentation.api.rest.v1.schemas.requests.event import CreateEventRequest, UpdateEventRequest
from show2go.modules.event.presentation.api.rest.v1.schemas.responses.event import EventResponse, TierResponse

logger = structlog.get_logger(__name__)

_ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}
_MAX_SIZE = 10 * 1024 * 1024


def _require_account(request: Request) -> dict:
    account_id = getattr(request.state, "account_id", None)
    if account_id is None:
        from litestar.exceptions import NotAuthorizedException
        raise NotAuthorizedException("Требуется аутентификация")
    return {"account_id": account_id, "is_organizer": getattr(request.state, "is_organizer", False)}


def _require_organizer(request: Request) -> dict:
    data = _require_account(request)
    if not data["is_organizer"]:
        from litestar.exceptions import PermissionDeniedException
        raise PermissionDeniedException("Требуются права организатора")
    return data


def _to_response(dto) -> EventResponse:
    return EventResponse(
        id=dto.id,
        organizer_id=dto.organizer_id,
        title=dto.title,
        description=dto.description,
        categories=dto.categories,
        venue_address=dto.venue_address,
        city=dto.city,
        starts_at=dto.starts_at,
        status=dto.status,
        moderation_status=dto.moderation_status,
        moderation_type=dto.moderation_type,
        tiers=[TierResponse(id=t.id, name=t.name, description=t.description, price=t.price, total=t.total, left=t.left, is_open=t.is_open) for t in dto.tiers],
        poster_urls=dto.poster_urls,
        age_restriction=dto.age_restriction,
        cashback_percent=dto.cashback_percent,
        pending_data=dto.pending_data,
        created_at=dto.created_at,
        reviewed_by=dto.reviewed_by,
        reviewed_at=dto.reviewed_at,
        rejection_reason=dto.rejection_reason,
    )


class EventsController(Controller):
    path = "/events"
    tags = ["Events"]

    @get("/", status_code=HTTP_200_OK)
    @inject
    async def list_events(
        self,
        use_case: FromDishka[GetEventsUseCase],
        city: str | None = None,
        category: str | None = None,
        search: str | None = None,
        limit: int = 20,
        offset: int = 0,
        organizer_id: UUID | None = None,
    ) -> list[EventResponse]:
        results = await use_case.execute(
            city=city, category=category, search=search, limit=limit, offset=offset,
            organizer_id=organizer_id,
        )
        return [_to_response(e) for e in results]

    @get("/count", status_code=HTTP_200_OK)
    @inject
    async def count_events(
        self,
        use_case: FromDishka[CountEventsUseCase],
        city: str | None = None,
        category: str | None = None,
        search: str | None = None,
    ) -> dict:
        total = await use_case.execute(city=city, category=category, search=search)
        return {"total": total}

    @get("/my", status_code=HTTP_200_OK)
    @inject
    async def get_my_events(
        self,
        request: Request,
        use_case: FromDishka[GetOrganizerEventsUseCase],
        limit: int = 20,
        offset: int = 0,
    ) -> list[EventResponse]:
        account = _require_organizer(request)
        results = await use_case.execute(
            organizer_id=account["account_id"], limit=limit, offset=offset
        )
        return [_to_response(e) for e in results]

    @get("/batch", status_code=HTTP_200_OK)
    @inject
    async def get_events_by_ids(
        self,
        use_case: FromDishka[GetEventsByIdsUseCase],
        ids: str = "",
    ) -> list[EventResponse]:
        """Bulk-загрузка событий по списку ID через ?ids=id1,id2,..."""
        if not ids:
            return []
        parsed = []
        for raw in ids.split(","):
            raw = raw.strip()
            if raw:
                try:
                    parsed.append(UUID(raw))
                except ValueError:
                    pass
        results = await use_case.execute(parsed)
        return [_to_response(e) for e in results]

    @get("/{event_id:uuid}", status_code=HTTP_200_OK)
    @inject
    async def get_event(
        self,
        event_id: UUID,
        use_case: FromDishka[GetEventUseCase],
    ) -> EventResponse:
        result = await use_case.execute(event_id)
        return _to_response(result)

    @post("/", status_code=HTTP_201_CREATED)
    @inject
    async def create_event(
        self,
        request: Request,
        data: CreateEventRequest,
        use_case: FromDishka[CreateEventUseCase],
    ) -> EventResponse:
        account = _require_organizer(request)
        dto = CreateEventDTO(
            organizer_id=account["account_id"],
            title=data.title,
            description=data.description,
            categories=data.categories,
            venue_address=data.venue_address,
            city=data.city,
            starts_at=data.starts_at,
            tiers=[CreateTierDTO(name=t.name, description=t.description, price=t.price, total=t.total) for t in data.tiers],
            poster_urls=data.poster_urls,
            age_restriction=data.age_restriction,
        )
        result = await use_case.execute(dto)
        return _to_response(result)

    @post("/photos", status_code=HTTP_201_CREATED)
    @inject
    async def upload_event_photo(
        self,
        request: Request,
        data: UploadFile = Body(media_type=RequestEncodingType.MULTI_PART),
    ) -> dict:
        _require_organizer(request)
        content = await data.read()
        content_type = data.content_type or ""
        if content_type not in _ALLOWED_TYPES:
            from litestar.exceptions import ValidationException
            raise ValidationException("Недопустимый тип файла. Разрешены: JPEG, PNG, WEBP, GIF")
        if len(content) > _MAX_SIZE:
            from litestar.exceptions import ValidationException
            raise ValidationException("Файл слишком большой. Максимум 10 МБ")

        media_root: Path = request.app.state.media_root
        events_dir = media_root / "events"
        events_dir.mkdir(parents=True, exist_ok=True)
        ext = content_type.split("/")[-1].replace("jpeg", "jpg")
        filename = f"{_uuid.uuid4()}.{ext}"
        filepath = events_dir / filename
        filepath.write_bytes(content)
        url = f"/media/events/{filename}"
        logger.info("event_photo_uploaded", url=url)
        return {"url": url}

    @post("/{event_id:uuid}/publish", status_code=HTTP_200_OK)
    @inject
    async def publish_event(
        self,
        request: Request,
        event_id: UUID,
        use_case: FromDishka[PublishEventUseCase],
    ) -> EventResponse:
        account = _require_organizer(request)
        result = await use_case.execute(
            event_id=event_id, organizer_id=account["account_id"]
        )
        return _to_response(result)

    @patch("/{event_id:uuid}", status_code=HTTP_200_OK)
    @inject
    async def update_event(
        self,
        request: Request,
        event_id: UUID,
        data: UpdateEventRequest,
        use_case: FromDishka[UpdateEventUseCase],
    ) -> EventResponse:
        account = _require_organizer(request)
        dto = UpdateEventDTO(
            title=data.title,
            description=data.description,
            categories=data.categories,
            venue_address=data.venue_address,
            city=data.city,
            starts_at=data.starts_at,
            poster_urls=data.poster_urls,
            age_restriction=data.age_restriction,
            tiers_to_add=[CreateTierDTO(name=t.name, description=t.description, price=t.price, total=t.total) for t in data.tiers_to_add],
            tiers_to_update=[UpdateTierDTO(tier_id=t.tier_id, price=t.price, is_open=t.is_open, name=t.name, description=t.description, total=t.total) for t in data.tiers_to_update],
        )
        result = await use_case.execute(
            event_id=event_id,
            organizer_id=account["account_id"],
            dto=dto,
        )
        return _to_response(result)

    @delete("/{event_id:uuid}", status_code=HTTP_204_NO_CONTENT)
    @inject
    async def delete_event(
        self,
        request: Request,
        event_id: UUID,
        use_case: FromDishka[DeleteEventUseCase],
    ) -> None:
        account = _require_organizer(request)
        await use_case.execute(
            event_id=event_id,
            organizer_id=account["account_id"],
        )
