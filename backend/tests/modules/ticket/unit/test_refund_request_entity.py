"""Unit-тесты RefundRequestEntity — переходы статусов."""

from decimal import Decimal
from uuid import uuid4

import pytest

from show2go.modules.ticket.domain.entities.refund_request import RefundRequestEntity
from show2go.modules.ticket.domain.exceptions import RefundRequestResolvedError


def make_request(**overrides) -> RefundRequestEntity:
    defaults = dict(
        id=uuid4(),
        ticket_id=uuid4(),
        account_id=uuid4(),
        amount_rub=Decimal("1500.00"),
    )
    defaults.update(overrides)
    return RefundRequestEntity(**defaults)


def test_new_request_defaults():
    req = make_request()
    assert req.status == "new"
    assert req.resolved_at is None


def test_confirm():
    confirmed = make_request().confirm()
    assert confirmed.status == "confirmed"
    assert confirmed.resolved_at is not None


def test_reject_with_comment():
    rejected = make_request().reject("вне срока")
    assert rejected.status == "rejected"
    assert rejected.admin_comment == "вне срока"
    assert rejected.resolved_at is not None


def test_cannot_confirm_twice():
    confirmed = make_request().confirm()
    with pytest.raises(RefundRequestResolvedError):
        confirmed.confirm()


def test_cannot_reject_after_confirm():
    confirmed = make_request().confirm()
    with pytest.raises(RefundRequestResolvedError):
        confirmed.reject()
