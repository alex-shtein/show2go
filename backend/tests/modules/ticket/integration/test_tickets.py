"""Интеграционные тесты репозитория билетов."""

from uuid import uuid4

import pytest

from show2go.modules.ticket.domain.entities.ticket import TicketEntity
from show2go.modules.ticket.domain.exceptions import TicketAlreadyUsedError


def make_ticket(
    event_id=None,
    account_id=None,
    qr_token=None,
    price_paid=250.0,
    currency="rub",
) -> TicketEntity:
    return TicketEntity(
        id=uuid4(),
        event_id=event_id or uuid4(),
        account_id=account_id or uuid4(),
        qr_token=qr_token or uuid4().hex,
        price_paid=price_paid,
        currency=currency,
        buyer_first_name="Иван",
        buyer_last_name="Иванов",
    )


# ─── Базовые CRUD ─────────────────────────────────────────────────────────────

async def test_save_and_get_by_id(uow):
    ticket = make_ticket()

    async with uow:
        await uow.tickets.save(ticket)
        await uow.commit()

    async with uow:
        found = await uow.tickets.get_by_id(ticket.id)

    assert found is not None
    assert found.id == ticket.id
    assert found.price_paid == ticket.price_paid
    assert found.buyer_first_name == "Иван"
    assert found.is_used is False


async def test_get_by_id_nonexistent(uow):
    async with uow:
        result = await uow.tickets.get_by_id(uuid4())
    assert result is None


async def test_save_and_get_by_qr_token(uow):
    qr = uuid4().hex
    ticket = make_ticket(qr_token=qr)

    async with uow:
        await uow.tickets.save(ticket)
        await uow.commit()

    async with uow:
        found = await uow.tickets.get_by_qr_token(qr)

    assert found is not None
    assert found.id == ticket.id


async def test_get_by_qr_token_nonexistent(uow):
    async with uow:
        result = await uow.tickets.get_by_qr_token("nonexistent_token")
    assert result is None


async def test_get_by_account(uow):
    account_id = uuid4()
    t1 = make_ticket(account_id=account_id)
    t2 = make_ticket(account_id=account_id)
    other = make_ticket()

    async with uow:
        await uow.tickets.save(t1)
        await uow.tickets.save(t2)
        await uow.tickets.save(other)
        await uow.commit()

    async with uow:
        result = await uow.tickets.get_by_account(account_id)

    assert len(result) == 2
    ids = {t.id for t in result}
    assert t1.id in ids
    assert t2.id in ids
    assert other.id not in ids


async def test_get_by_account_empty(uow):
    async with uow:
        result = await uow.tickets.get_by_account(uuid4())
    assert result == []


# ─── mark_used + update ───────────────────────────────────────────────────────

async def test_update_mark_used(uow):
    ticket = make_ticket()

    async with uow:
        await uow.tickets.save(ticket)
        await uow.commit()

    used = ticket.mark_used()

    async with uow:
        await uow.tickets.update(used)
        await uow.commit()

    async with uow:
        found = await uow.tickets.get_by_id(ticket.id)

    assert found.is_used is True
    assert found.used_at is not None


async def test_mark_used_twice_raises(uow):
    ticket = make_ticket()

    async with uow:
        await uow.tickets.save(ticket)
        await uow.commit()

    used = ticket.mark_used()
    with pytest.raises(TicketAlreadyUsedError):
        used.mark_used()


# ─── Поля сохраняются корректно ──────────────────────────────────────────────

async def test_preserves_all_fields(uow):
    event_id = uuid4()
    account_id = uuid4()
    ticket = TicketEntity(
        id=uuid4(),
        event_id=event_id,
        account_id=account_id,
        qr_token="unique_qr_abc",
        price_paid=1500.50,
        currency="showcash",
        buyer_first_name="Мария",
        buyer_last_name="Петрова",
    )

    async with uow:
        await uow.tickets.save(ticket)
        await uow.commit()

    async with uow:
        found = await uow.tickets.get_by_id(ticket.id)

    assert found.event_id == event_id
    assert found.account_id == account_id
    assert found.price_paid == 1500.50
    assert found.currency == "showcash"
    assert found.buyer_first_name == "Мария"
    assert found.buyer_last_name == "Петрова"
    assert found.qr_token == "unique_qr_abc"


# ─── scanned_by ───────────────────────────────────────────────────────────────

async def test_scanned_by_default_none(uow):
    ticket = make_ticket()
    async with uow:
        await uow.tickets.save(ticket)
        await uow.commit()

    async with uow:
        found = await uow.tickets.get_by_id(ticket.id)
    assert found.scanned_by is None


async def test_mark_used_with_scanned_by_persists(uow):
    ticket = make_ticket()
    async with uow:
        await uow.tickets.save(ticket)
        await uow.commit()

    used = ticket.mark_used(scanned_by="Волонтёр Петя")
    async with uow:
        await uow.tickets.update(used)
        await uow.commit()

    async with uow:
        found = await uow.tickets.get_by_id(ticket.id)
    assert found.scanned_by == "Волонтёр Петя"
    assert found.is_used is True
