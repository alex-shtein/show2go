"""Unit-тесты TransactionEntity — без БД."""

from decimal import Decimal
from uuid import uuid4

import pytest

from show2go.modules.finance.domain.exceptions import DomainValidationError
from show2go.modules.finance.domain.entities.transaction import TransactionEntity
from show2go.modules.finance.domain.value_objects.enums import CurrencyType, DirectionType, TransactionType


def make_transaction(**overrides) -> TransactionEntity:
    defaults = dict(
        id=uuid4(),
        account_id=uuid4(),
        type=TransactionType.PURCHASE,
        amount=Decimal("500"),
        currency=CurrencyType.RUB,
        direction=DirectionType.DEBIT,
        description="Покупка билета",
    )
    defaults.update(overrides)
    return TransactionEntity(**defaults)


def test_valid_transaction():
    tx = make_transaction()
    assert tx.amount == Decimal("500")


def test_zero_amount_rejected():
    with pytest.raises(DomainValidationError):
        make_transaction(amount=Decimal("0"))


def test_negative_amount_rejected():
    with pytest.raises(DomainValidationError):
        make_transaction(amount=Decimal("-100"))


def test_reference_id_optional():
    tx = make_transaction(reference_id=None)
    assert tx.reference_id is None


def test_reference_id_set():
    ref = uuid4()
    tx = make_transaction(reference_id=ref)
    assert tx.reference_id == ref


def test_entity_is_immutable():
    tx = make_transaction()
    with pytest.raises(Exception):
        tx.amount = Decimal("999")  # type: ignore[misc]
