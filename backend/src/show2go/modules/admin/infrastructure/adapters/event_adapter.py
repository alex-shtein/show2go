"""In-process адаптер event для admin (единственная реализация, без Protocol)."""

from uuid import UUID

from show2go.modules.admin.application.dtos.event_moderation import EventModerationDTO
from show2go.modules.event.application.use_cases.event import (
    ApproveModerationUseCase,
    GetEventUseCase,
    GetModerationHistoryUseCase,
    GetPendingModerationEventsUseCase,
    RejectModerationUseCase,
)
from show2go.modules.event.application.use_cases.platform import (
    GetPlatformCashbackUseCase,
    GetPlatformCommissionUseCase,
    SetPlatformCashbackUseCase,
    SetPlatformCommissionUseCase,
)


def _enum(value) -> str:
    return value.value if hasattr(value, "value") else str(value)


def _to_info(e) -> EventModerationDTO:
    return EventModerationDTO(
        id=e.id,
        title=e.title,
        organizer_id=e.organizer_id,
        status=_enum(e.status),
        moderation_status=_enum(e.moderation_status),
        moderation_type=_enum(e.moderation_type),
        description=e.description,
        categories=e.categories or [],
        city=e.city,
        venue_address=e.venue_address,
        starts_at=e.starts_at.isoformat() if e.starts_at else None,
        tiers=[{"id": str(t.id), "name": t.name, "description": t.description, "price": str(t.price), "total": t.total, "left": t.left, "is_open": t.is_open} for t in e.tiers],
        poster_urls=e.poster_urls or [],
        age_restriction=e.age_restriction,
        cashback_percent=e.cashback_percent,
        pending_data=e.pending_data,
        reviewed_by=str(e.reviewed_by) if e.reviewed_by else None,
        reviewed_at=e.reviewed_at.isoformat() if e.reviewed_at else None,
        rejection_reason=e.rejection_reason,
    )


class AdminEventAdapter:
    """Транслирует event-данные для admin (единственная реализация, без Protocol)."""

    def __init__(
        self,
        pending: GetPendingModerationEventsUseCase,
        approve: ApproveModerationUseCase,
        reject: RejectModerationUseCase,
        history: GetModerationHistoryUseCase,
        get_cashback: GetPlatformCashbackUseCase,
        set_cashback: SetPlatformCashbackUseCase,
        get_commission: "GetPlatformCommissionUseCase",
        set_commission: "SetPlatformCommissionUseCase",
        get_event: GetEventUseCase,
    ) -> None:
        self._get_event = get_event
        self._pending = pending
        self._approve = approve
        self._reject = reject
        self._history = history
        self._get_cashback = get_cashback
        self._set_cashback = set_cashback
        self._get_commission = get_commission
        self._set_commission = set_commission

    async def get_pending_moderation(self, limit: int = 20, offset: int = 0) -> list[EventModerationDTO]:
        events = await self._pending.execute(limit=limit, offset=offset)
        return [_to_info(e) for e in events]

    async def get_organizer_id(self, event_id: UUID) -> UUID | None:
        event = await self._get_event.execute(event_id)
        return event.organizer_id

    async def approve_moderation(self, event_id: UUID, reviewed_by: UUID | None = None) -> None:
        await self._approve.execute(event_id, reviewed_by)

    async def reject_moderation(self, event_id: UUID, reason: str, reviewed_by: UUID | None = None) -> None:
        await self._reject.execute(event_id, reviewed_by, reason)

    async def get_moderation_history(self, limit: int = 20, offset: int = 0) -> list[EventModerationDTO]:
        events = await self._history.execute(limit=limit, offset=offset)
        return [_to_info(e) for e in events]

    async def get_cashback(self) -> float:
        return float(await self._get_cashback.execute())

    async def set_cashback(self, percent: float) -> None:
        await self._set_cashback.execute(int(percent))

    async def get_commission(self) -> float:
        return float(await self._get_commission.execute())

    async def set_commission(self, percent: float) -> None:
        await self._set_commission.execute(int(percent))
