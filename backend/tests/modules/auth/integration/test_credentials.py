"""Интеграционные тесты репозитория учётных данных."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from show2go.modules.auth.application.exceptions import AccountAlreadyExistsError
from show2go.modules.auth.domain.entities.credential import CredentialEntity


def make_credential(**overrides) -> CredentialEntity:
    return CredentialEntity(
        id=overrides.get("id", uuid4()),
        email=overrides.get("email", f"user_{uuid4().hex[:8]}@example.com"),
        hashed_password=overrides.get("hashed_password", "$2b$12$fakehash"),
        is_active=overrides.get("is_active", True),
        is_banned=overrides.get("is_banned", False),
        is_organizer=overrides.get("is_organizer", False),
        role=overrides.get("role", "user"),
        created_at=overrides.get("created_at", datetime.now(UTC)),
    )


async def test_save_and_get_by_email(uow):
    cred = make_credential(email="find@example.com")
    async with uow:
        await uow.credentials.save(cred)
        await uow.commit()

    async with uow:
        found = await uow.credentials.get_by_email("find@example.com")

    assert found is not None
    assert found.email == "find@example.com"
    assert found.id == cred.id


async def test_save_and_get_by_id(uow):
    cred = make_credential()
    async with uow:
        await uow.credentials.save(cred)
        await uow.commit()

    async with uow:
        found = await uow.credentials.get_by_id(cred.id)

    assert found is not None
    assert found.id == cred.id


async def test_get_nonexistent_by_email(uow):
    async with uow:
        result = await uow.credentials.get_by_email("nobody@example.com")
    assert result is None


async def test_get_nonexistent_by_id(uow):
    async with uow:
        result = await uow.credentials.get_by_id(uuid4())
    assert result is None


async def test_update_ban(uow):
    cred = make_credential(is_banned=False)
    async with uow:
        await uow.credentials.save(cred)
        await uow.commit()

    from dataclasses import replace
    banned = replace(cred, is_banned=True)
    async with uow:
        await uow.credentials.update(banned)
        await uow.commit()

    async with uow:
        found = await uow.credentials.get_by_id(cred.id)
    assert found.is_banned is True


async def test_update_role(uow):
    cred = make_credential(role="user")
    async with uow:
        await uow.credentials.save(cred)
        await uow.commit()

    from dataclasses import replace
    promoted = replace(cred, role="admin")
    async with uow:
        await uow.credentials.update(promoted)
        await uow.commit()

    async with uow:
        found = await uow.credentials.get_by_id(cred.id)
    assert found.role == "admin"


async def test_update_is_organizer(uow):
    cred = make_credential(is_organizer=False)
    async with uow:
        await uow.credentials.save(cred)
        await uow.commit()

    from dataclasses import replace
    updated = replace(cred, is_organizer=True)
    async with uow:
        await uow.credentials.update(updated)
        await uow.commit()

    async with uow:
        found = await uow.credentials.get_by_id(cred.id)
    assert found.is_organizer is True


async def test_default_role_is_user(uow):
    cred = make_credential()
    async with uow:
        await uow.credentials.save(cred)
        await uow.commit()

    async with uow:
        found = await uow.credentials.get_by_id(cred.id)
    assert found.role == "user"
