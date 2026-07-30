"""Unit-тесты ProfileEntity — без БД."""

from decimal import Decimal
from uuid import uuid4

import pytest

from show2go.modules.account.domain.exceptions import DomainValidationError
from show2go.modules.account.domain.entities.profile import ProfileEntity
from show2go.modules.account.domain.value_objects.enums import Gender


def make_profile(**overrides) -> ProfileEntity:
    defaults = dict(
        account_id=uuid4(),
        email="user@example.com",
        username="testuser",
        first_name="Иван",
        last_name="Иванов",
        gender=Gender.M,
    )
    defaults.update(overrides)
    return ProfileEntity(**defaults)


def test_valid_profile():
    profile = make_profile()
    assert profile.is_active is True
    assert profile.is_banned is False
    assert profile.showcash_balance == Decimal(0)


@pytest.mark.parametrize("email", ["notanemail", "@domain.com", "user@", "user@domain"])
def test_invalid_email(email):
    with pytest.raises(DomainValidationError):
        make_profile(email=email)


def test_username_uppercase_rejected():
    with pytest.raises(DomainValidationError):
        make_profile(username="UserName")


def test_username_special_chars_rejected():
    with pytest.raises(DomainValidationError):
        make_profile(username="user-name")


def test_username_underscore_allowed():
    profile = make_profile(username="user_name")
    assert profile.username == "user_name"


def test_negative_showcash_rejected():
    with pytest.raises(DomainValidationError):
        make_profile(showcash_balance=Decimal("-0.01"))


def test_empty_first_name_rejected():
    with pytest.raises(DomainValidationError):
        make_profile(first_name="")
