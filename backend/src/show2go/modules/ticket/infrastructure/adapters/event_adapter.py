"""In-process адаптер event для саги покупки (единственная реализация, без Protocol)."""

from decimal import Decimal
from uuid import UUID

from show2go.modules.event.domain.value_objects.enums import EventStatus
from show2go.modules.event.infrastructure.db.uow import SqlAlchemyUoW as EventUoW
from show2go.modules.ticket.application.dtos.event import EventDTO, SlotReservation
from show2go.modules.ticket.domain.entities.ticket import TicketEntity
from show2go.modules.ticket.application.exceptions import ConflictError, NotFoundError


class TicketEventAdapter:
    """Транслирует event-данные для ticket через event UoW (общая сессия)."""

    def __init__(self, uow: EventUoW) -> None:
        self._uow = uow

    async def reserve_slot(self, event_id: UUID, tier_id: UUID) -> SlotReservation:
        event = await self._uow.events.get_by_id(event_id)
        if event is None:
            raise NotFoundError("Событие не найдено")
        if event.status != EventStatus.PUBLISHED:
            raise ConflictError("Событие не опубликовано")
        from show2go.modules.event.domain.entities.ticket_tier import TierError
        tier = await self._uow.tiers.get_by_id_for_update(tier_id)
        if tier is None or tier.event_id != event_id:
            raise NotFoundError("Тариф не найден")
        try:
            updated_tier = tier.decrement()
        except TierError as exc:
            raise ConflictError(str(exc)) from exc
        await self._uow.tiers.update(updated_tier)  # без commit
        return SlotReservation(
            title=event.title,
            tier_id=tier.id,
            tier_name=tier.name,
            tier_price=tier.price,
            cashback_percent=float(event.cashback_percent or 0),
            tiers_left=updated_tier.left,
            starts_at=event.starts_at,
            city=event.city,
            venue_address=event.venue_address,
            organizer_id=event.organizer_id,
        )

    async def get_commission_percent(self) -> Decimal:
        """Комиссия площадки из настроек (для отчёта агента, этап В)."""
        return Decimal(await self._uow.platform_settings.get_commission())

    async def release_slot(self, tier_id: UUID) -> None:
        from show2go.modules.event.domain.entities.ticket_tier import TierError
        tier = await self._uow.tiers.get_by_id_for_update(tier_id)
        if tier is None:
            return
        try:
            updated = tier.increment()
        except TierError:
            return
        await self._uow.tiers.update(updated)  # без commit

    async def get_events_by_ids(self, event_ids: list[UUID]) -> list[EventDTO]:
        events = await self._uow.events.get_by_ids(event_ids)
        tier_counts = await self._uow.tiers.count_by_event_ids([e.id for e in events])
        return [
            EventDTO(
                id=e.id,
                title=e.title,
                starts_at=e.starts_at,
                city=e.city,
                venue_address=e.venue_address,
                status=e.status.value if hasattr(e.status, "value") else str(e.status),
                poster_urls=e.poster_urls or [],
                cashback_percent=float(e.cashback_percent or 0),
                categories=e.categories or [],
                age_restriction=e.age_restriction,
                tier_count=tier_counts.get(e.id, 1),
                organizer_id=e.organizer_id,
            )
            for e in events
        ]
