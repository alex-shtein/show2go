"""Unit-тесты EventEntity и TicketTierEntity — без БД."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from show2go.modules.event.domain.entities.event import DomainEventError, EventEntity
from show2go.modules.event.domain.entities.ticket_tier import TicketTierEntity, TierError
from show2go.modules.event.domain.value_objects.enums import EventStatus, ModerationEventType, ModerationStatus
from show2go.modules.event.domain.exceptions import DomainValidationError


def make_event(**overrides) -> EventEntity:
    defaults = dict(
        id=uuid4(),
        organizer_id=uuid4(),
        title="Рок-фестиваль",
        description="Большой концерт",
        categories=["музыка"],
        venue_address="ул. Ленина, 1",
        city="Москва",
        starts_at=datetime.now(UTC) + timedelta(days=10),
        status=EventStatus.DRAFT,
        moderation_status=ModerationStatus.APPROVED,
        moderation_type=ModerationEventType.CREATE,
    )
    defaults.update(overrides)
    return EventEntity(**defaults)


def make_tier(event_id=None, **overrides) -> TicketTierEntity:
    defaults = dict(
        id=uuid4(),
        event_id=event_id or uuid4(),
        name="Стандарт",
        description="",
        price=Decimal("500"),
        total=100,
        left=100,
        is_open=True,
    )
    defaults.update(overrides)
    return TicketTierEntity(**defaults)


# ── EventEntity: инварианты ────────────────────────────────────────────────────

def test_empty_title_rejected():
    with pytest.raises(Exception):
        make_event(title="")


def test_entity_is_immutable():
    event = make_event()
    with pytest.raises(Exception):
        event.title = "другое"  # type: ignore[misc]


# ── EventEntity: publish ────────────────────────────────────────────────────────

def test_publish_approved_event():
    event = make_event(moderation_status=ModerationStatus.APPROVED)
    published = event.publish()
    assert published.status == EventStatus.PUBLISHED


def test_publish_pending_event_rejected():
    event = make_event(moderation_status=ModerationStatus.PENDING_REVIEW)
    with pytest.raises(DomainEventError):
        event.publish()


def test_publish_rejected_event_rejected():
    event = make_event(moderation_status=ModerationStatus.REJECTED)
    with pytest.raises(DomainEventError):
        event.publish()


# ── EventEntity: cancel ─────────────────────────────────────────────────────────

def test_cancel_published_event():
    event = make_event(status=EventStatus.PUBLISHED)
    canceled = event.cancel()
    assert canceled.status == EventStatus.CANCELED


def test_cancel_draft_event():
    event = make_event(status=EventStatus.DRAFT)
    canceled = event.cancel()
    assert canceled.status == EventStatus.CANCELED


def test_cancel_already_canceled_rejected():
    event = make_event(status=EventStatus.CANCELED)
    with pytest.raises(DomainEventError):
        event.cancel()


def test_cancel_passed_event_rejected():
    event = make_event(status=EventStatus.PASSED)
    with pytest.raises(DomainEventError):
        event.cancel()


# ── EventEntity: moderation ────────────────────────────────────────────────────

def test_approve_pending_event():
    event = make_event(moderation_status=ModerationStatus.PENDING_REVIEW)
    approved = event.approve_moderation()
    assert approved.moderation_status == ModerationStatus.APPROVED


def test_approve_already_approved_rejected():
    event = make_event(moderation_status=ModerationStatus.APPROVED)
    with pytest.raises(DomainEventError):
        event.approve_moderation()


def test_reject_pending_event():
    event = make_event(moderation_status=ModerationStatus.PENDING_REVIEW)
    rejected = event.reject_moderation()
    assert rejected.moderation_status == ModerationStatus.REJECTED


def test_reject_already_approved_rejected():
    event = make_event(moderation_status=ModerationStatus.APPROVED)
    with pytest.raises(DomainEventError):
        event.reject_moderation()


def test_approve_update_applies_pending_data():
    event = make_event(
        moderation_status=ModerationStatus.PENDING_REVIEW,
        moderation_type=ModerationEventType.UPDATE,
        pending_data={"title": "Новое название"},
    )
    approved = event.approve_moderation()
    assert approved.title == "Новое название"
    assert approved.pending_data is None


# ── TicketTierEntity: инварианты ───────────────────────────────────────────────

def test_tier_negative_price_rejected():
    with pytest.raises(DomainValidationError):
        make_tier(price=Decimal("-1"))


def test_tier_zero_total_rejected():
    with pytest.raises(DomainValidationError):
        make_tier(total=0, left=0)


def test_tier_left_exceeds_total_rejected():
    with pytest.raises(DomainValidationError):
        make_tier(total=10, left=11)


def test_tier_empty_name_rejected():
    with pytest.raises(DomainValidationError):
        make_tier(name="")


def test_tier_free_allowed():
    tier = make_tier(price=Decimal("0"))
    assert tier.price == Decimal("0")


# ── TicketTierEntity: decrement / increment ────────────────────────────────────

def test_tier_decrement():
    tier = make_tier(total=10, left=5)
    updated = tier.decrement()
    assert updated.left == 4


def test_tier_decrement_no_tickets_left():
    tier = make_tier(total=10, left=0)
    with pytest.raises(TierError):
        tier.decrement()


def test_tier_decrement_closed_tier():
    tier = make_tier(is_open=False)
    with pytest.raises(TierError):
        tier.decrement()


def test_tier_increment():
    tier = make_tier(total=10, left=5)
    updated = tier.increment()
    assert updated.left == 6


def test_tier_increment_already_max():
    tier = make_tier(total=10, left=10)
    with pytest.raises(TierError):
        tier.increment()


# ── TicketTierEntity: close_sales / update_price ───────────────────────────────

def test_tier_close_sales():
    tier = make_tier(is_open=True)
    closed = tier.close_sales()
    assert not closed.is_open


def test_tier_open_sales():
    tier = make_tier(is_open=False)
    opened = tier.open_sales()
    assert opened.is_open


def test_tier_update_price():
    tier = make_tier(price=Decimal("500"))
    updated = tier.update_price(Decimal("750"))
    assert updated.price == Decimal("750")


def test_tier_update_price_negative_rejected():
    tier = make_tier()
    with pytest.raises(DomainValidationError):
        tier.update_price(Decimal("-1"))


def test_tier_is_immutable():
    tier = make_tier()
    with pytest.raises(Exception):
        tier.price = Decimal("999")  # type: ignore[misc]
