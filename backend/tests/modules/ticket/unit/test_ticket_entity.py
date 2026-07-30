"""Unit-тесты TicketEntity — без БД."""

from uuid import uuid4

import pytest

from show2go.modules.ticket.domain.entities.ticket import TicketEntity
from show2go.modules.ticket.domain.exceptions import TicketAlreadyUsedError, TicketRefundedError


def make_ticket(**overrides) -> TicketEntity:
    defaults = dict(
        id=uuid4(),
        event_id=uuid4(),
        account_id=uuid4(),
        qr_token="token-abc123",
        price_paid=500.0,
        currency="rub",
        buyer_first_name="Иван",
        buyer_last_name="Иванов",
    )
    defaults.update(overrides)
    return TicketEntity(**defaults)


def test_new_ticket_is_not_used():
    ticket = make_ticket()
    assert ticket.is_used is False
    assert ticket.used_at is None


def test_mark_used():
    ticket = make_ticket()
    used = ticket.mark_used()
    assert used.is_used is True
    assert used.used_at is not None


def test_mark_used_twice_raises():
    ticket = make_ticket()
    used = ticket.mark_used()
    with pytest.raises(TicketAlreadyUsedError):
        used.mark_used()


def test_mark_used_preserves_fields():
    ticket = make_ticket()
    used = ticket.mark_used()
    assert used.id == ticket.id
    assert used.event_id == ticket.event_id
    assert used.account_id == ticket.account_id
    assert used.qr_token == ticket.qr_token
    assert used.price_paid == ticket.price_paid
    assert used.currency == ticket.currency


def test_entity_is_immutable():
    ticket = make_ticket()
    with pytest.raises(Exception):
        ticket.is_used = True  # type: ignore[misc]


# ─── scanned_by ───────────────────────────────────────────────────────────────

def test_scanned_by_default_none():
    ticket = make_ticket()
    assert ticket.scanned_by is None


def test_mark_used_with_scanned_by():
    ticket = make_ticket()
    used = ticket.mark_used(scanned_by="Алексей")
    assert used.scanned_by == "Алексей"


def test_mark_used_without_scanned_by_stays_none():
    ticket = make_ticket()
    used = ticket.mark_used()
    assert used.scanned_by is None


def test_mark_used_preserves_scanned_by_none_on_double_call():
    ticket = make_ticket()
    used = ticket.mark_used(scanned_by="Волонтёр")
    with pytest.raises(TicketAlreadyUsedError):
        used.mark_used(scanned_by="Другой")


# ─── возврат ──────────────────────────────────────────────────────────────────

def test_mark_refunded():
    ticket = make_ticket()
    refunded = ticket.mark_refunded()
    assert refunded.is_refunded is True
    assert refunded.refunded_at is not None


def test_used_ticket_cannot_be_refunded():
    used = make_ticket().mark_used()
    with pytest.raises(TicketAlreadyUsedError):
        used.mark_refunded()


def test_refunded_ticket_cannot_be_used():
    refunded = make_ticket().mark_refunded()
    with pytest.raises(TicketRefundedError):
        refunded.mark_used()


def test_mark_refunded_twice_raises():
    refunded = make_ticket().mark_refunded()
    with pytest.raises(TicketRefundedError):
        refunded.mark_refunded()
