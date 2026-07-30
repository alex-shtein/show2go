"""Use cases событий."""

import dataclasses
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import final
from uuid import UUID, uuid4

import structlog

from show2go.modules.event.application.exceptions import ConflictError, NotFoundError

from show2go.modules.event.application.dtos.event import (
    CreateEventDTO,
    CreateTierDTO,
    EventDTO,
    ReserveSlotResultDTO,
    TierDTO,
    UpdateEventDTO,
    UpdateTierDTO,
)
from show2go.modules.event.application.interfaces.uow import UoWProtocol
from show2go.modules.event.domain.entities.event import DomainEventError, EventEntity
from show2go.modules.event.domain.entities.ticket_tier import TicketTierEntity, TierError
from show2go.modules.event.domain.value_objects.enums import EventStatus, ModerationEventType, ModerationStatus

logger = structlog.get_logger(__name__)


class AccessDeniedError(Exception):
    """Доступ запрещён."""


class ValidationError(Exception):
    """Ошибка валидации данных."""


def _tier_to_dto(tier: TicketTierEntity) -> TierDTO:
    return TierDTO(
        id=tier.id,
        name=tier.name,
        description=tier.description,
        price=tier.price,
        total=tier.total,
        left=tier.left,
        is_open=tier.is_open,
    )


def _to_dto(e: EventEntity, tiers: list[TicketTierEntity]) -> EventDTO:
    return EventDTO(
        id=e.id,
        organizer_id=e.organizer_id,
        title=e.title,
        description=e.description,
        categories=e.categories,
        venue_address=e.venue_address,
        city=e.city,
        starts_at=e.starts_at,
        status=e.status,
        moderation_status=e.moderation_status,
        moderation_type=e.moderation_type,
        tiers=[_tier_to_dto(t) for t in tiers],
        poster_urls=e.poster_urls,
        age_restriction=e.age_restriction,
        cashback_percent=e.cashback_percent,
        pending_data=e.pending_data,
        created_at=e.created_at,
        reviewed_by=e.reviewed_by,
        reviewed_at=e.reviewed_at,
        rejection_reason=e.rejection_reason,
    )


def _validate_tiers(tiers: list[CreateTierDTO]) -> None:
    if not tiers:
        raise ValidationError("Событие должно иметь хотя бы один тариф")
    for t in tiers:
        if t.price < 0:
            raise ValidationError(f"Цена тарифа «{t.name}» не может быть отрицательной")
        if t.total < 1:
            raise ValidationError(f"Количество билетов тарифа «{t.name}» должно быть не менее 1")


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class CreateEventUseCase:
    """Создаёт событие в статусе draft, ожидающее модерации."""

    _uow: UoWProtocol

    async def execute(self, dto: CreateEventDTO) -> EventDTO:
        _validate_tiers(dto.tiers)
        async with self._uow as uow:
            event = EventEntity(
                id=uuid4(),
                organizer_id=dto.organizer_id,
                title=dto.title,
                description=dto.description,
                categories=dto.categories,
                venue_address=dto.venue_address,
                city=dto.city,
                starts_at=dto.starts_at,
                status=EventStatus.DRAFT,
                moderation_status=ModerationStatus.PENDING_REVIEW,
                moderation_type=ModerationEventType.CREATE,
                poster_urls=dto.poster_urls,
                age_restriction=dto.age_restriction,
                created_at=datetime.now(UTC),
            )
            tiers = [
                TicketTierEntity(
                    id=uuid4(),
                    event_id=event.id,
                    name=t.name,
                    description=t.description,
                    price=t.price,
                    total=t.total,
                    left=t.total,
                )
                for t in dto.tiers
            ]
            await uow.events.save(event)
            await uow.tiers.save_many(tiers)
            await uow.commit()
            logger.info("event_created", event_id=str(event.id))
            return _to_dto(event, tiers)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class PublishEventUseCase:
    """Публикует событие организатора (только после одобрения модерации)."""

    _uow: UoWProtocol

    async def execute(self, event_id: UUID, organizer_id: UUID) -> EventDTO:
        async with self._uow as uow:
            event = await uow.events.get_by_id(event_id)
            if event is None:
                raise NotFoundError(f"Событие {event_id} не найдено")
            if event.organizer_id != organizer_id:
                raise AccessDeniedError("Публиковать можно только свои события")
            published = event.publish()
            await uow.events.update(published)
            await uow.commit()
            tiers = await uow.tiers.get_by_event_id(event_id)
            logger.info("event_published", event_id=str(event_id))
            return _to_dto(published, tiers)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ReserveSlotUseCase:
    """Резервирует слот в конкретном тарифе — атомарный декремент left."""

    _uow: UoWProtocol

    async def execute(self, event_id: UUID, tier_id: UUID) -> ReserveSlotResultDTO:
        async with self._uow as uow:
            event = await uow.events.get_by_id(event_id)
            if event is None:
                raise NotFoundError(f"Событие {event_id} не найдено")
            if event.status != EventStatus.PUBLISHED:
                raise DomainEventError("Событие не опубликовано")
            tier = await uow.tiers.get_by_id_for_update(tier_id)
            if tier is None or tier.event_id != event_id:
                raise NotFoundError(f"Тариф {tier_id} не найден")
            try:
                updated_tier = tier.decrement()
            except TierError as exc:
                raise ConflictError(str(exc)) from exc
            await uow.tiers.update(updated_tier)
            await uow.commit()
            return ReserveSlotResultDTO(
                title=event.title,
                tier_id=tier.id,
                tier_name=tier.name,
                tier_price=tier.price,
                cashback_percent=event.cashback_percent,
                tiers_left=updated_tier.left,
            )


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ReleaseSlotUseCase:
    """Освобождает ранее зарезервированный слот — компенсирующий вызов."""

    _uow: UoWProtocol

    async def execute(self, tier_id: UUID) -> None:
        async with self._uow as uow:
            tier = await uow.tiers.get_by_id_for_update(tier_id)
            if tier is None:
                return
            try:
                updated = tier.increment()
            except TierError:
                return
            await uow.tiers.update(updated)
            await uow.commit()
        logger.info("slot_released", tier_id=str(tier_id))


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ApproveModerationUseCase:
    """Одобряет событие на модерации (для администратора)."""

    _uow: UoWProtocol

    async def execute(self, event_id: UUID, reviewed_by: UUID | None = None) -> EventDTO:
        from dataclasses import replace as dc_replace
        from decimal import Decimal as _Decimal
        async with self._uow as uow:
            event = await uow.events.get_by_id(event_id)
            if event is None:
                raise NotFoundError(f"Событие {event_id} не найдено")
            # Отложенные правки тарифов (сохранены в pending_data при редактировании опубликованного)
            pending = event.pending_data or {}
            pending_tiers_add = pending.get("tiers_to_add") or []
            pending_tiers_update = pending.get("tiers_to_update") or []
            approved = event.approve_moderation()
            if event.moderation_type == ModerationEventType.CREATE:
                result = approved.publish()
            else:
                result = approved
            result = dc_replace(result, reviewed_by=reviewed_by, reviewed_at=datetime.now(UTC))
            await uow.events.update(result)

            # Применяем отложенные тарифы
            if pending_tiers_add:
                await uow.tiers.save_many([
                    TicketTierEntity(
                        id=uuid4(), event_id=event_id, name=t["name"],
                        description=t.get("description", ""), price=_Decimal(str(t["price"])),
                        total=int(t["total"]), left=int(t["total"]),
                    )
                    for t in pending_tiers_add
                ])
            for u in pending_tiers_update:
                tier = await uow.tiers.get_by_id(UUID(u["tier_id"]))
                if tier is None or tier.event_id != event_id:
                    continue
                if u.get("price") is not None:
                    tier = tier.update_price(_Decimal(str(u["price"])))
                if u.get("name") is not None:
                    tier = tier.update_name(u["name"])
                if u.get("description") is not None:
                    tier = tier.update_description(u["description"])
                if u.get("total") is not None:
                    tier = tier.update_total(int(u["total"]))
                if u.get("is_open") is not None:
                    tier = tier.open_sales() if u["is_open"] else tier.close_sales()
                await uow.tiers.update(tier)

            await uow.commit()
            tiers = await uow.tiers.get_by_event_id(event_id)
            logger.info("event_moderation_approved", event_id=str(event_id))
            return _to_dto(result, tiers)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class RejectModerationUseCase:
    """Отклоняет событие на модерации (для администратора)."""

    _uow: UoWProtocol

    async def execute(self, event_id: UUID, reviewed_by: UUID | None = None, rejection_reason: str | None = None) -> EventDTO:
        from dataclasses import replace as dc_replace
        async with self._uow as uow:
            event = await uow.events.get_by_id(event_id)
            if event is None:
                raise NotFoundError(f"Событие {event_id} не найдено")
            rejected = event.reject_moderation()
            rejected = dc_replace(rejected, reviewed_by=reviewed_by, reviewed_at=datetime.now(UTC), rejection_reason=rejection_reason)
            await uow.events.update(rejected)
            await uow.commit()
            tiers = await uow.tiers.get_by_event_id(event_id)
            logger.info("event_moderation_rejected", event_id=str(event_id))
            return _to_dto(rejected, tiers)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetModerationHistoryUseCase:
    _uow: UoWProtocol

    async def execute(self, limit: int = 20, offset: int = 0) -> list[EventDTO]:
        async with self._uow as uow:
            events = await uow.events.get_moderation_history(limit=limit, offset=offset)
            result = []
            for e in events:
                tiers = await uow.tiers.get_by_event_id(e.id)
                result.append(_to_dto(e, tiers))
            return result


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetEventsByIdsUseCase:
    _uow: UoWProtocol

    async def execute(self, event_ids: list[UUID]) -> list[EventDTO]:
        async with self._uow as uow:
            events = await uow.events.get_by_ids(event_ids)
            result = []
            for e in events:
                tiers = await uow.tiers.get_by_event_id(e.id)
                result.append(_to_dto(e, tiers))
            return result


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetEventUseCase:
    _uow: UoWProtocol

    async def execute(self, event_id: UUID) -> EventDTO:
        async with self._uow as uow:
            event = await uow.events.get_by_id(event_id)
            if event is None:
                raise NotFoundError(f"Событие {event_id} не найдено")
            tiers = await uow.tiers.get_by_event_id(event_id)
            return _to_dto(event, tiers)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetEventsUseCase:
    _uow: UoWProtocol

    async def execute(
        self,
        city: str | None = None,
        category: str | None = None,
        search: str | None = None,
        limit: int = 20,
        offset: int = 0,
        organizer_id: UUID | None = None,
    ) -> list[EventDTO]:
        async with self._uow as uow:
            events = await uow.events.get_published(
                city=city, category=category, search=search, limit=limit, offset=offset,
                organizer_id=organizer_id,
            )
            result = []
            for e in events:
                tiers = await uow.tiers.get_by_event_id(e.id)
                result.append(_to_dto(e, tiers))
            return result


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class CountEventsUseCase:
    _uow: UoWProtocol

    async def execute(
        self,
        city: str | None = None,
        category: str | None = None,
        search: str | None = None,
    ) -> int:
        async with self._uow as uow:
            return await uow.events.count_published(city=city, category=category, search=search)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetOrganizerEventsUseCase:
    _uow: UoWProtocol

    async def execute(self, organizer_id: UUID, limit: int = 20, offset: int = 0) -> list[EventDTO]:
        async with self._uow as uow:
            events = await uow.events.get_by_organizer(organizer_id, limit=limit, offset=offset)
            result = []
            for e in events:
                tiers = await uow.tiers.get_by_event_id(e.id)
                result.append(_to_dto(e, tiers))
            return result


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class UpdateEventUseCase:
    """Обновляет поля черновика или отправляет изменения на проверку."""

    _uow: UoWProtocol

    async def execute(self, event_id: UUID, organizer_id: UUID, dto: UpdateEventDTO) -> EventDTO:
        async with self._uow as uow:
            event = await uow.events.get_by_id(event_id)
            if event is None:
                raise NotFoundError(f"Событие {event_id} не найдено")
            if event.organizer_id != organizer_id:
                raise AccessDeniedError("Редактировать можно только свои события")
            if event.status not in (EventStatus.DRAFT, EventStatus.PUBLISHED):
                raise AccessDeniedError("Редактировать можно только черновики и опубликованные события")
            if event.starts_at and event.starts_at < datetime.now(UTC):
                raise AccessDeniedError("Редактирование недоступно: событие уже прошло")

            if event.status == EventStatus.PUBLISHED:
                pending: dict = {}
                if dto.title is not None:
                    pending["title"] = dto.title
                if dto.description is not None:
                    pending["description"] = dto.description
                if dto.categories is not None:
                    pending["categories"] = dto.categories
                if dto.venue_address is not None:
                    pending["venue_address"] = dto.venue_address
                if dto.city is not None:
                    pending["city"] = dto.city
                if dto.starts_at is not None:
                    pending["starts_at"] = dto.starts_at.isoformat()
                if dto.poster_urls is not None:
                    pending["poster_urls"] = dto.poster_urls
                if dto.age_restriction is not None:
                    pending["age_restriction"] = dto.age_restriction
                # Правки тарифов у опубликованного события — тоже через модерацию:
                # складываем в pending_data и применяем при одобрении.
                if dto.tiers_to_add:
                    _validate_tiers(dto.tiers_to_add)
                    pending["tiers_to_add"] = [
                        {"name": t.name, "description": t.description, "price": str(t.price), "total": t.total}
                        for t in dto.tiers_to_add
                    ]
                if dto.tiers_to_update:
                    pending["tiers_to_update"] = [
                        {
                            "tier_id": str(u.tier_id),
                            "price": str(u.price) if u.price is not None else None,
                            "is_open": u.is_open,
                            "name": u.name,
                            "description": u.description,
                            "total": u.total,
                        }
                        for u in dto.tiers_to_update
                    ]
                updated = dataclasses.replace(
                    event,
                    moderation_status=ModerationStatus.PENDING_REVIEW,
                    moderation_type=ModerationEventType.UPDATE,
                    pending_data=pending if pending else event.pending_data,
                )
            else:
                new_moderation_status = (
                    ModerationStatus.PENDING_REVIEW
                    if event.moderation_status == ModerationStatus.REJECTED
                    else event.moderation_status
                )
                updated = dataclasses.replace(
                    event,
                    moderation_status=new_moderation_status,
                    title=dto.title if dto.title is not None else event.title,
                    description=dto.description if dto.description is not None else event.description,
                    categories=dto.categories if dto.categories is not None else event.categories,
                    venue_address=dto.venue_address if dto.venue_address is not None else event.venue_address,
                    city=dto.city if dto.city is not None else event.city,
                    starts_at=dto.starts_at if dto.starts_at is not None else event.starts_at,
                    poster_urls=dto.poster_urls if dto.poster_urls is not None else event.poster_urls,
                    age_restriction=dto.age_restriction if dto.age_restriction is not None else event.age_restriction,
                )

            await uow.events.update(updated)

            # Тарифы применяем сразу только для черновика. У опубликованного события
            # они уже сложены в pending_data и применятся при одобрении модерации.
            if event.status != EventStatus.PUBLISHED:
                if dto.tiers_to_add:
                    _validate_tiers(dto.tiers_to_add)
                    new_tiers = [
                        TicketTierEntity(
                            id=uuid4(),
                            event_id=event_id,
                            name=t.name,
                            description=t.description,
                            price=t.price,
                            total=t.total,
                            left=t.total,
                        )
                        for t in dto.tiers_to_add
                    ]
                    await uow.tiers.save_many(new_tiers)

                for update in dto.tiers_to_update:
                    tier = await uow.tiers.get_by_id(update.tier_id)
                    if tier is None or tier.event_id != event_id:
                        continue
                    if update.price is not None:
                        tier = tier.update_price(update.price)
                    if update.name is not None:
                        tier = tier.update_name(update.name)
                    if update.description is not None:
                        tier = tier.update_description(update.description)
                    if update.total is not None:
                        tier = tier.update_total(update.total)
                    if update.is_open is not None:
                        tier = tier.open_sales() if update.is_open else tier.close_sales()
                    await uow.tiers.update(tier)

            await uow.commit()
            tiers = await uow.tiers.get_by_event_id(event_id)
            logger.info("event_updated", event_id=str(event_id))
            return _to_dto(updated, tiers)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class DeleteEventUseCase:
    """Удаляет черновик события."""

    _uow: UoWProtocol

    async def execute(self, event_id: UUID, organizer_id: UUID) -> None:
        async with self._uow as uow:
            event = await uow.events.get_by_id(event_id)
            if event is None:
                raise NotFoundError(f"Событие {event_id} не найдено")
            if event.organizer_id != organizer_id:
                raise AccessDeniedError("Удалять можно только свои события")
            if event.status != EventStatus.DRAFT:
                raise AccessDeniedError("Удалять можно только черновики")
            await uow.events.delete(event_id)
            await uow.commit()
            logger.info("event_deleted", event_id=str(event_id))


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetPendingModerationEventsUseCase:
    _uow: UoWProtocol

    async def execute(self, limit: int = 20, offset: int = 0) -> list[EventDTO]:
        async with self._uow as uow:
            events = await uow.events.get_pending_moderation(limit=limit, offset=offset)
            result = []
            for e in events:
                tiers = await uow.tiers.get_by_event_id(e.id)
                result.append(_to_dto(e, tiers))
            return result
