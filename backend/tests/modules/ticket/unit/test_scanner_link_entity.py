"""Unit-тесты ScannerLinkEntity — без БД."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from show2go.modules.ticket.domain.entities.scanner_link import ScannerLinkEntity, SESSION_DURATION_HOURS
from show2go.modules.ticket.domain.exceptions import ScannerLinkExpiredError


def make_link(**overrides) -> ScannerLinkEntity:
    defaults = dict(
        id=uuid4(),
        event_id=uuid4(),
        organizer_id=uuid4(),
        token="abc123",
    )
    defaults.update(overrides)
    return ScannerLinkEntity(**defaults)


# ─── Первичная активация ──────────────────────────────────────────────────────

def test_new_link_is_not_active():
    link = make_link()
    assert link.is_active is False
    assert link.activated_at is None
    assert link.expires_at is None


def test_activate_sets_timestamps():
    link = make_link()
    activated = link.activate()
    assert activated.activated_at is not None
    assert activated.expires_at is not None


def test_activate_sets_correct_session_duration():
    link = make_link()
    activated = link.activate()
    delta = activated.expires_at - activated.activated_at
    assert delta == timedelta(hours=SESSION_DURATION_HOURS)


def test_activated_link_is_active():
    link = make_link()
    activated = link.activate()
    assert activated.is_active is True


def test_activate_preserves_fields():
    link = make_link()
    activated = link.activate()
    assert activated.id == link.id
    assert activated.event_id == link.event_id
    assert activated.organizer_id == link.organizer_id
    assert activated.token == link.token


# ─── Повторное открытие ───────────────────────────────────────────────────────

def test_reopen_active_session_returns_same():
    link = make_link()
    activated = link.activate()
    reopened = activated.activate()
    # Повторный вызов возвращает тот же объект — сессия не сбрасывается
    assert reopened is activated


# ─── Истёкшая сессия ──────────────────────────────────────────────────────────

def test_activate_expired_raises():
    past = datetime.now(UTC) - timedelta(hours=4)
    link = make_link(
        activated_at=past,
        expires_at=past + timedelta(hours=SESSION_DURATION_HOURS),
    )
    with pytest.raises(ScannerLinkExpiredError):
        link.activate()


def test_expired_link_is_not_active():
    past = datetime.now(UTC) - timedelta(hours=4)
    link = make_link(
        activated_at=past,
        expires_at=past + timedelta(hours=SESSION_DURATION_HOURS),
    )
    assert link.is_active is False


# ─── Иммутабельность ──────────────────────────────────────────────────────────

def test_entity_is_immutable():
    link = make_link()
    with pytest.raises(Exception):
        link.token = "hack"  # type: ignore[misc]


# ─── name ─────────────────────────────────────────────────────────────────────

def test_name_default_none():
    link = make_link()
    assert link.name is None


def test_name_preserved_after_activate():
    link = make_link(name="Мария")
    activated = link.activate()
    assert activated.name == "Мария"


# ─── deactivate ───────────────────────────────────────────────────────────────

def test_deactivate_active_link():
    now = datetime.now(UTC)
    link = make_link(
        activated_at=now,
        expires_at=now + timedelta(hours=SESSION_DURATION_HOURS),
    )
    assert link.is_active is True
    deactivated = link.deactivate()
    assert deactivated.is_active is False


def test_deactivate_inactive_link_returns_same():
    link = make_link()
    result = link.deactivate()
    assert result is link


def test_deactivate_preserves_fields():
    now = datetime.now(UTC)
    link = make_link(
        name="Волонтёр",
        activated_at=now,
        expires_at=now + timedelta(hours=SESSION_DURATION_HOURS),
    )
    deactivated = link.deactivate()
    assert deactivated.id == link.id
    assert deactivated.event_id == link.event_id
    assert deactivated.token == link.token
    assert deactivated.name == link.name
    assert deactivated.activated_at == link.activated_at


def test_deactivate_expired_link_returns_same():
    past = datetime.now(UTC) - timedelta(hours=4)
    link = make_link(
        activated_at=past,
        expires_at=past + timedelta(hours=SESSION_DURATION_HOURS),
    )
    result = link.deactivate()
    assert result is link
