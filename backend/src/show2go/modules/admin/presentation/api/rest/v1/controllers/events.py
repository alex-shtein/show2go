"""Контроллер модерации событий."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Controller, get, put, post
from litestar.exceptions import ClientException, PermissionDeniedException
from litestar.connection import Request

from show2go.modules.admin.infrastructure.adapters.account_adapter import AdminAccountAdapter
from show2go.modules.admin.infrastructure.adapters.event_adapter import AdminEventAdapter
from show2go.modules.admin.presentation.api.rest.v1.schemas.requests.admin import SetCashbackRequest, SetCommissionRequest
from show2go.modules.admin.presentation.api.rest.v1.schemas.responses.event import (
    CashbackResponse,
    CommissionResponse,
    EventModerationResponse,
)


class EventsController(Controller):
    path = "/api/v1/admin/events"

    @get("/pending")
    @inject
    async def get_pending_moderation(
        self,
        request: Request,
        event_service: FromDishka[AdminEventAdapter],
        limit: int = 20,
        offset: int = 0,
    ) -> list[EventModerationResponse]:
        items = await event_service.get_pending_moderation(limit=limit, offset=offset)
        return [
            EventModerationResponse(
                id=i.id,
                title=i.title,
                organizer_id=i.organizer_id,
                status=i.status,
                moderation_status=i.moderation_status,
                moderation_type=i.moderation_type,
                description=i.description,
                categories=i.categories,
                city=i.city,
                venue_address=i.venue_address,
                starts_at=i.starts_at,
                tiers=i.tiers,
                poster_urls=i.poster_urls,
                age_restriction=i.age_restriction,
                cashback_percent=i.cashback_percent,
                pending_data=i.pending_data,
            )
            for i in items
        ]

    @get("/history")
    @inject
    async def get_history(
        self,
        request: Request,
        event_service: FromDishka[AdminEventAdapter],
        account_service: FromDishka[AdminAccountAdapter],
        limit: int = 20,
        offset: int = 0,
    ) -> list[EventModerationResponse]:
        import asyncio
        items = await event_service.get_moderation_history(limit=limit, offset=offset)
        reviewer_ids = list({i.reviewed_by for i in items if i.reviewed_by})
        accounts = await account_service.get_accounts_by_ids(
            [UUID(r) if isinstance(r, str) else r for r in reviewer_ids]
        ) if reviewer_ids else []
        id_to_username = {str(a.id): a.username for a in accounts}
        return [
            EventModerationResponse(
                id=i.id,
                title=i.title,
                organizer_id=i.organizer_id,
                status=i.status,
                moderation_status=i.moderation_status,
                moderation_type=i.moderation_type,
                description=i.description,
                categories=i.categories,
                city=i.city,
                venue_address=i.venue_address,
                starts_at=i.starts_at,
                tiers=i.tiers,
                poster_urls=i.poster_urls,
                age_restriction=i.age_restriction,
                cashback_percent=i.cashback_percent,
                pending_data=i.pending_data,
                reviewed_by=i.reviewed_by,
                reviewed_at=i.reviewed_at,
                rejection_reason=i.rejection_reason,
                reviewed_by_username=id_to_username.get(str(i.reviewed_by)) if i.reviewed_by else None,
            )
            for i in items
        ]

    @post("/{event_id:uuid}/approve")
    @inject
    async def approve(
        self,
        event_id: UUID,
        request: Request,
        event_service: FromDishka[AdminEventAdapter],
        account_service: FromDishka[AdminAccountAdapter],
    ) -> dict:
        # Гейт фискализации: поставщик в чеке — организатор события (агентская схема).
        # Без ИНН и наименования ЮЛ/ИП чек уйдёт без реквизитов поставщика и вся
        # выручка будет признана доходом S2G — такое событие в продажу не пускаем.
        organizer_id = await event_service.get_organizer_id(event_id)
        if organizer_id is None or not await account_service.has_fiscal_requisites(organizer_id):
            raise ClientException(
                "Нельзя одобрить: у организатора не заполнены ИНН и наименование ЮЛ/ИП "
                "(нужны для фискального чека)"
            )
        reviewed_by = request.state.get("account_id")
        await event_service.approve_moderation(event_id, reviewed_by=reviewed_by)
        return {"success": True}

    @post("/{event_id:uuid}/reject")
    @inject
    async def reject(
        self,
        event_id: UUID,
        request: Request,
        event_service: FromDishka[AdminEventAdapter],
    ) -> dict:
        reviewed_by = request.state.get("account_id")
        reason = ""
        body = await request.json()
        if isinstance(body, dict):
            reason = body.get("reason", "")
        await event_service.reject_moderation(event_id, reason, reviewed_by=reviewed_by)
        return {"success": True}


class PlatformController(Controller):
    path = "/api/v1/admin/platform"

    @get("/cashback")
    @inject
    async def get_cashback(
        self,
        request: Request,
        event_service: FromDishka[AdminEventAdapter],
    ) -> CashbackResponse:
        percent = await event_service.get_cashback()
        return CashbackResponse(cashback_percent=percent)

    @put("/cashback")
    @inject
    async def set_cashback(
        self,
        request: Request,
        data: SetCashbackRequest,
        event_service: FromDishka[AdminEventAdapter],
    ) -> CashbackResponse:
        if request.state.get("role") != "superadmin":
            raise PermissionDeniedException("Только суперадмин может изменять кэшбек")
        await event_service.set_cashback(data.cashback_percent)
        return CashbackResponse(cashback_percent=data.cashback_percent)

    @get("/commission")
    @inject
    async def get_commission(
        self,
        request: Request,
        event_service: FromDishka[AdminEventAdapter],
    ) -> CommissionResponse:
        percent = await event_service.get_commission()
        return CommissionResponse(commission_percent=percent)

    @put("/commission")
    @inject
    async def set_commission(
        self,
        request: Request,
        data: SetCommissionRequest,
        event_service: FromDishka[AdminEventAdapter],
    ) -> CommissionResponse:
        if request.state.get("role") != "superadmin":
            raise PermissionDeniedException("Только суперадмин может изменять комиссию")
        await event_service.set_commission(data.commission_percent)
        return CommissionResponse(commission_percent=data.commission_percent)
