"""Интеграционные тесты репозитория заявок организаторов."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from show2go.modules.admin.domain.entities.organizer_request import OrganizerRequestEntity


def make_request(
    account_id=None,
    status="pending",
    organizer_id=None,
    reviewed_at=None,
) -> OrganizerRequestEntity:
    return OrganizerRequestEntity(
        id=uuid4(),
        account_id=account_id or uuid4(),
        brand_name="ТестБренд",
        inn="123456789012",
        description="Организую события",
        status=status,  # type: ignore[arg-type]
        organizer_id=organizer_id,
        reviewed_at=reviewed_at,
    )


# ─── Базовые CRUD ─────────────────────────────────────────────────────────────

async def test_save_and_get_by_id(uow):
    request = make_request()

    async with uow:
        await uow.organizer_requests.save(request)
        await uow.commit()

    async with uow:
        found = await uow.organizer_requests.get_by_id(request.id)

    assert found is not None
    assert found.id == request.id
    assert found.brand_name == "ТестБренд"
    assert found.status == "pending"
    assert found.organizer_id is None


async def test_get_by_id_nonexistent(uow):
    async with uow:
        result = await uow.organizer_requests.get_by_id(uuid4())
    assert result is None


# ─── get_pending ──────────────────────────────────────────────────────────────

async def test_get_pending_returns_only_pending(uow):
    pending1 = make_request(status="pending")
    pending2 = make_request(status="pending")
    approved = make_request(
        status="approved",
        organizer_id=uuid4(),
        reviewed_at=datetime.now(UTC),
    )
    rejected = make_request(status="rejected", reviewed_at=datetime.now(UTC))

    async with uow:
        for r in [pending1, pending2, approved, rejected]:
            await uow.organizer_requests.save(r)
        await uow.commit()

    async with uow:
        result = await uow.organizer_requests.get_pending()

    assert len(result) == 2
    ids = {r.id for r in result}
    assert pending1.id in ids
    assert pending2.id in ids
    assert approved.id not in ids
    assert rejected.id not in ids


async def test_get_pending_empty(uow):
    async with uow:
        result = await uow.organizer_requests.get_pending()
    assert result == []


# ─── get_by_account_id ────────────────────────────────────────────────────────

async def test_get_by_account_id_filters_correctly(uow):
    account_id = uuid4()
    own1 = make_request(account_id=account_id)
    own2 = make_request(account_id=account_id, status="approved", organizer_id=uuid4(), reviewed_at=datetime.now(UTC))
    other = make_request()

    async with uow:
        for r in [own1, own2, other]:
            await uow.organizer_requests.save(r)
        await uow.commit()

    async with uow:
        result = await uow.organizer_requests.get_by_account_id(account_id)

    assert len(result) == 2
    ids = {r.id for r in result}
    assert own1.id in ids
    assert own2.id in ids
    assert other.id not in ids


async def test_get_by_account_id_no_results(uow):
    async with uow:
        result = await uow.organizer_requests.get_by_account_id(uuid4())
    assert result == []


# ─── update (approve / reject) ───────────────────────────────────────────────

async def test_update_approve(uow):
    request = make_request(status="pending")

    async with uow:
        await uow.organizer_requests.save(request)
        await uow.commit()

    organizer_id = uuid4()
    reviewed_at = datetime.now(UTC)
    approved = OrganizerRequestEntity(
        id=request.id,
        account_id=request.account_id,
        brand_name=request.brand_name,
        inn=request.inn,
        description=request.description,
        status="approved",
        organizer_id=organizer_id,
        reviewed_at=reviewed_at,
        created_at=request.created_at,
    )

    async with uow:
        await uow.organizer_requests.update(approved)
        await uow.commit()

    async with uow:
        found = await uow.organizer_requests.get_by_id(request.id)

    assert found.status == "approved"
    assert found.organizer_id == organizer_id
    assert found.reviewed_at is not None


async def test_update_reject(uow):
    request = make_request(status="pending")

    async with uow:
        await uow.organizer_requests.save(request)
        await uow.commit()

    reviewed_at = datetime.now(UTC)
    rejected = OrganizerRequestEntity(
        id=request.id,
        account_id=request.account_id,
        brand_name=request.brand_name,
        inn=request.inn,
        description=request.description,
        status="rejected",
        organizer_id=None,
        reviewed_at=reviewed_at,
        created_at=request.created_at,
    )

    async with uow:
        await uow.organizer_requests.update(rejected)
        await uow.commit()

    async with uow:
        found = await uow.organizer_requests.get_by_id(request.id)

    assert found.status == "rejected"
    assert found.organizer_id is None
    assert found.reviewed_at is not None


# ─── Поля сохраняются корректно ──────────────────────────────────────────────

async def test_preserves_all_fields(uow):
    account_id = uuid4()
    request = OrganizerRequestEntity(
        id=uuid4(),
        account_id=account_id,
        brand_name="МойБренд ООО",
        inn="987654321098",
        description="Подробное описание деятельности",
    )

    async with uow:
        await uow.organizer_requests.save(request)
        await uow.commit()

    async with uow:
        found = await uow.organizer_requests.get_by_id(request.id)

    assert found.account_id == account_id
    assert found.brand_name == "МойБренд ООО"
    assert found.inn == "987654321098"
    assert found.description == "Подробное описание деятельности"
    assert found.status == "pending"
    assert found.organizer_id is None
    assert found.reviewed_at is None
