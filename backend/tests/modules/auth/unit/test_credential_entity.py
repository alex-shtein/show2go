"""Unit-тесты CredentialEntity — без БД."""

from uuid import uuid4

import pytest

from show2go.modules.auth.domain.entities.credential import CredentialEntity
from show2go.modules.auth.domain.exceptions import DomainValidationError


def make_credential(**overrides) -> CredentialEntity:
    defaults = dict(
        id=uuid4(),
        email="user@example.com",
        hashed_password="$2b$12$hashed",
        role="user",
    )
    defaults.update(overrides)
    return CredentialEntity(**defaults)


@pytest.mark.parametrize("email", ["notanemail", "@domain.com", "user@", "user@domain"])
def test_invalid_email(email):
    with pytest.raises(DomainValidationError):
        make_credential(email=email)


def test_valid_credential():
    cred = make_credential()
    assert cred.is_active is True
    assert cred.is_banned is False
    assert cred.is_organizer is False
    assert cred.role == "user"


def test_default_role_is_user():
    cred = make_credential()
    assert cred.role == "user"


def test_admin_role():
    cred = make_credential(role="admin")
    assert cred.role == "admin"


def test_superadmin_role():
    cred = make_credential(role="superadmin")
    assert cred.role == "superadmin"


def test_entity_is_immutable():
    cred = make_credential()
    with pytest.raises(Exception):
        cred.email = "other@example.com"  # type: ignore[misc]
