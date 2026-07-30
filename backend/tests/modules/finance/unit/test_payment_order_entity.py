"""Unit-тесты PaymentOrderEntity — без БД."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from show2go.modules.finance.domain.entities.payment_order import PaymentOrderEntity
from show2go.modules.finance.domain.exceptions import DomainValidationError


def make_order(**overrides) -> PaymentOrderEntity:
    defaults = dict(
        id=uuid4(),
        account_id=uuid4(),
        event_id=uuid4(),
        tier_id=uuid4(),
        amount_rub=Decimal("2000"),
        showcash_applied=Decimal("0"),
        event_title="Концерт",
        tier_name="Стандарт",
        cashback_percent=Decimal("0"),
    )
    defaults.update(overrides)
    return PaymentOrderEntity(**defaults)


# ── Инварианты ─────────────────────────────────────────────────────────────────

def test_negative_amount_rejected():
    with pytest.raises(DomainValidationError):
        make_order(amount_rub=Decimal("-1"))


def test_negative_showcash_rejected():
    with pytest.raises(DomainValidationError):
        make_order(showcash_applied=Decimal("-1"))


def test_empty_order_rejected():
    with pytest.raises(DomainValidationError):
        make_order(amount_rub=Decimal("0"), showcash_applied=Decimal("0"))


# ── Переходы статусов ──────────────────────────────────────────────────────────

def test_pending_to_held_sets_ticket():
    ticket_id = uuid4()
    held = make_order().hold(ticket_id)
    assert held.status == "held"
    assert held.ticket_id == ticket_id


def test_held_to_completed():
    order = make_order().hold(uuid4()).complete()
    assert order.status == "completed"


def test_pending_to_failed():
    assert make_order().fail().status == "failed"


def test_pending_to_expired():
    assert make_order().expire().status == "expired"


def test_completed_is_terminal():
    order = make_order().hold(uuid4()).complete()
    with pytest.raises(DomainValidationError):
        order.fail()


def test_expired_cannot_be_held():
    order = make_order().expire()
    with pytest.raises(DomainValidationError):
        order.hold(uuid4())


def test_attach_bank_order():
    order = make_order().attach_bank_order("bank-123")
    assert order.bank_order_id == "bank-123"
    assert order.status == "pending"


# ── Протухание ─────────────────────────────────────────────────────────────────

def test_is_expired_true_after_deadline():
    now = datetime.now(UTC)
    order = make_order(expires_at=now - timedelta(minutes=1))
    assert order.is_expired(now)


def test_is_expired_false_before_deadline():
    now = datetime.now(UTC)
    order = make_order(expires_at=now + timedelta(minutes=5))
    assert not order.is_expired(now)


def test_held_order_never_expires():
    now = datetime.now(UTC)
    order = make_order(expires_at=now - timedelta(minutes=1)).hold(uuid4())
    assert not order.is_expired(now)
