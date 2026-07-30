"""Интеграционные тесты use cases событий."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from show2go.modules.event.application.exceptions import NotFoundError
from show2go.modules.event.application.dtos.event import CreateEventDTO, CreateTierDTO, UpdateEventDTO, UpdateTierDTO
from show2go.modules.event.application.use_cases.event import (
    ApproveModerationUseCase,
    CreateEventUseCase,
    GetEventUseCase,
    GetEventsUseCase,
    PublishEventUseCase,
    RejectModerationUseCase,
    ReleaseSlotUseCase,
    ReserveSlotUseCase,
    UpdateEventUseCase,
)
from show2go.modules.event.domain.entities.event import DomainEventError
from show2go.modules.event.domain.value_objects.enums import EventStatus, ModerationStatus


def make_create_dto(**overrides) -> CreateEventDTO:
    tiers = overrides.pop("tiers", None) or [
        CreateTierDTO(name="Стандарт", description="", price=Decimal("500"), total=overrides.pop("tickets_total", 100))
    ]
    return CreateEventDTO(
        organizer_id=overrides.get("organizer_id", uuid4()),
        title=overrides.get("title", "Рок-фестиваль"),
        description=overrides.get("description", "Большой концерт"),
        categories=overrides.get("categories", ["музыка"]),
        venue_address=overrides.get("venue_address", "ул. Ленина, 1"),
        city=overrides.get("city", "Москва"),
        starts_at=overrides.get("starts_at", datetime.now(UTC) + timedelta(days=10)),
        tiers=tiers,
    )


async def test_create_and_get_event(uow):
    dto = make_create_dto()
    created = await CreateEventUseCase(_uow=uow).execute(dto)

    fetched = await GetEventUseCase(_uow=uow).execute(created.id)

    assert fetched.id == created.id
    assert fetched.title == dto.title
    assert fetched.status == EventStatus.DRAFT
    assert fetched.moderation_status == ModerationStatus.PENDING_REVIEW
    assert len(fetched.tiers) == 1
    assert fetched.tiers[0].name == "Стандарт"
    assert fetched.tiers[0].price == Decimal("500")
    assert fetched.tiers[0].left == fetched.tiers[0].total


async def test_get_nonexistent_event(uow):
    with pytest.raises(NotFoundError):
        await GetEventUseCase(_uow=uow).execute(uuid4())


async def test_approve_moderation(uow):
    dto = make_create_dto()
    created = await CreateEventUseCase(_uow=uow).execute(dto)

    approved = await ApproveModerationUseCase(_uow=uow).execute(created.id)

    assert approved.moderation_status == ModerationStatus.APPROVED


async def test_reject_moderation(uow):
    dto = make_create_dto()
    created = await CreateEventUseCase(_uow=uow).execute(dto)

    rejected = await RejectModerationUseCase(_uow=uow).execute(created.id)

    assert rejected.moderation_status == ModerationStatus.REJECTED


async def test_approve_nonexistent_event(uow):
    with pytest.raises(NotFoundError):
        await ApproveModerationUseCase(_uow=uow).execute(uuid4())


async def test_publish_after_approval(uow):
    dto = make_create_dto()
    created = await CreateEventUseCase(_uow=uow).execute(dto)
    await ApproveModerationUseCase(_uow=uow).execute(created.id)

    published = await PublishEventUseCase(_uow=uow).execute(created.id, created.organizer_id)

    assert published.status == EventStatus.PUBLISHED


async def test_publish_without_approval_fails(uow):
    dto = make_create_dto()
    created = await CreateEventUseCase(_uow=uow).execute(dto)

    with pytest.raises(DomainEventError):
        await PublishEventUseCase(_uow=uow).execute(created.id, created.organizer_id)


async def test_update_draft_event(uow):
    dto = make_create_dto(title="Старое название")
    created = await CreateEventUseCase(_uow=uow).execute(dto)

    update_dto = UpdateEventDTO(title="Новое название", city="Санкт-Петербург")
    await UpdateEventUseCase(_uow=uow).execute(created.id, created.organizer_id, update_dto)

    fetched = await GetEventUseCase(_uow=uow).execute(created.id)
    assert fetched.title == "Новое название"
    assert fetched.city == "Санкт-Петербург"


async def test_update_other_organizer_event_denied(uow):
    from show2go.modules.event.application.use_cases.event import AccessDeniedError
    dto = make_create_dto()
    created = await CreateEventUseCase(_uow=uow).execute(dto)

    update_dto = UpdateEventDTO(title="Взлом")
    with pytest.raises(AccessDeniedError):
        await UpdateEventUseCase(_uow=uow).execute(created.id, uuid4(), update_dto)


async def test_get_published_events_filter_by_city(uow):
    organizer_id = uuid4()
    await CreateEventUseCase(_uow=uow).execute(make_create_dto(organizer_id=organizer_id, city="Москва"))
    created2 = await CreateEventUseCase(_uow=uow).execute(make_create_dto(organizer_id=organizer_id, city="Казань"))

    await ApproveModerationUseCase(_uow=uow).execute(created2.id)
    await PublishEventUseCase(_uow=uow).execute(created2.id, organizer_id)

    events = await GetEventsUseCase(_uow=uow).execute(city="Казань")
    assert len(events) == 1
    assert events[0].city == "Казань"


async def test_reserve_and_release_slot(uow):
    dto = make_create_dto(tickets_total=5)
    created = await CreateEventUseCase(_uow=uow).execute(dto)
    await ApproveModerationUseCase(_uow=uow).execute(created.id)
    await PublishEventUseCase(_uow=uow).execute(created.id, created.organizer_id)

    tier_id = created.tiers[0].id
    reserved = await ReserveSlotUseCase(_uow=uow).execute(created.id, tier_id)
    assert reserved.tiers_left == 4

    fetched = await GetEventUseCase(_uow=uow).execute(created.id)
    assert fetched.tiers[0].left == 4

    await ReleaseSlotUseCase(_uow=uow).execute(tier_id)
    fetched = await GetEventUseCase(_uow=uow).execute(created.id)
    assert fetched.tiers[0].left == 5


async def test_create_event_with_multiple_tiers(uow):
    dto = make_create_dto(tiers=[
        CreateTierDTO(name="Стандарт", description="Обычный", price=Decimal("500"), total=100),
        CreateTierDTO(name="VIP", description="Лучшие места", price=Decimal("2000"), total=20),
    ])
    created = await CreateEventUseCase(_uow=uow).execute(dto)

    fetched = await GetEventUseCase(_uow=uow).execute(created.id)
    assert len(fetched.tiers) == 2
    names = {t.name for t in fetched.tiers}
    assert names == {"Стандарт", "VIP"}


async def test_update_tier_price(uow):
    dto = make_create_dto()
    created = await CreateEventUseCase(_uow=uow).execute(dto)
    tier_id = created.tiers[0].id

    update_dto = UpdateEventDTO(
        tiers_to_update=[UpdateTierDTO(tier_id=tier_id, price=Decimal("750"))]
    )
    updated = await UpdateEventUseCase(_uow=uow).execute(created.id, created.organizer_id, update_dto)

    assert updated.tiers[0].price == Decimal("750")


async def test_close_tier_prevents_reservation(uow):
    from show2go.modules.event.application.exceptions import ConflictError
    dto = make_create_dto()
    created = await CreateEventUseCase(_uow=uow).execute(dto)
    tier_id = created.tiers[0].id

    # Закрыть продажи через UpdateEvent
    update_dto = UpdateEventDTO(
        tiers_to_update=[UpdateTierDTO(tier_id=tier_id, is_open=False)]
    )
    await UpdateEventUseCase(_uow=uow).execute(created.id, created.organizer_id, update_dto)
    await ApproveModerationUseCase(_uow=uow).execute(created.id)
    await PublishEventUseCase(_uow=uow).execute(created.id, created.organizer_id)

    with pytest.raises(ConflictError):
        await ReserveSlotUseCase(_uow=uow).execute(created.id, tier_id)
