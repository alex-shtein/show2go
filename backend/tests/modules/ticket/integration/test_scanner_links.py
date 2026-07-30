"""Интеграционные тесты сканер-ссылок."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from show2go.modules.ticket.application.use_cases.scanner_link import (
    ActivateScannerLinkUseCase,
    CreateScannerLinkUseCase,
    DeactivateScannerLinkUseCase,
    ListScannerLinksUseCase,
    ScanWithSessionUseCase,
)
from show2go.modules.ticket.domain.entities.scanner_link import ScannerLinkEntity, SESSION_DURATION_HOURS
from show2go.modules.ticket.domain.entities.ticket import TicketEntity
from show2go.modules.ticket.domain.exceptions import ScannerLinkExpiredError, ScannerSessionInactiveError, TicketWrongEventError
from show2go.modules.ticket.application.exceptions import NotFoundError


def make_link(event_id=None, organizer_id=None, **overrides) -> ScannerLinkEntity:
    return ScannerLinkEntity(
        id=uuid4(),
        event_id=event_id or uuid4(),
        organizer_id=organizer_id or uuid4(),
        token=uuid4().hex,
        **overrides,
    )


def make_ticket(event_id=None, qr_token=None) -> TicketEntity:
    return TicketEntity(
        id=uuid4(),
        event_id=event_id or uuid4(),
        account_id=uuid4(),
        qr_token=qr_token or uuid4().hex,
        price_paid=500.0,
        currency="rub",
        buyer_first_name="Иван",
        buyer_last_name="Иванов",
    )


# ─── Репозиторий ─────────────────────────────────────────────────────────────

async def test_save_and_get_by_token(uow):
    link = make_link()
    async with uow:
        await uow.scanner_links.save(link)
        await uow.commit()

    async with uow:
        found = await uow.scanner_links.get_by_token(link.token)

    assert found is not None
    assert found.id == link.id
    assert found.event_id == link.event_id
    assert found.activated_at is None


async def test_get_by_token_nonexistent(uow):
    async with uow:
        result = await uow.scanner_links.get_by_token("nonexistent")
    assert result is None


async def test_get_by_event_returns_only_event_links(uow):
    event_id = uuid4()
    l1 = make_link(event_id=event_id)
    l2 = make_link(event_id=event_id)
    other = make_link()

    async with uow:
        await uow.scanner_links.save(l1)
        await uow.scanner_links.save(l2)
        await uow.scanner_links.save(other)
        await uow.commit()

    async with uow:
        result = await uow.scanner_links.get_by_event(event_id)

    ids = {l.id for l in result}
    assert l1.id in ids
    assert l2.id in ids
    assert other.id not in ids


async def test_update_persists_activation(uow):
    link = make_link()
    async with uow:
        await uow.scanner_links.save(link)
        await uow.commit()

    activated = link.activate()
    async with uow:
        await uow.scanner_links.update(activated)
        await uow.commit()

    async with uow:
        found = await uow.scanner_links.get_by_token(link.token)

    assert found.activated_at is not None
    assert found.expires_at is not None
    assert found.is_active is True


# ─── CreateScannerLinkUseCase ─────────────────────────────────────────────────

async def test_create_link(uow):
    event_id = uuid4()
    organizer_id = uuid4()
    uc = CreateScannerLinkUseCase(_uow=uow)
    dto = await uc.execute(event_id=event_id, organizer_id=organizer_id)

    assert dto.event_id == event_id
    assert dto.organizer_id == organizer_id
    assert dto.token != ""
    assert dto.activated_at is None
    assert dto.is_active is False


async def test_create_multiple_links_for_same_event(uow):
    event_id = uuid4()
    organizer_id = uuid4()
    uc = CreateScannerLinkUseCase(_uow=uow)

    dto1 = await uc.execute(event_id=event_id, organizer_id=organizer_id)
    dto2 = await uc.execute(event_id=event_id, organizer_id=organizer_id)

    assert dto1.token != dto2.token


# ─── ListScannerLinksUseCase ──────────────────────────────────────────────────

async def test_list_links_empty(uow):
    uc = ListScannerLinksUseCase(_uow=uow)
    result = await uc.execute(event_id=uuid4())
    assert result == []


async def test_list_links(uow):
    event_id = uuid4()
    l1 = make_link(event_id=event_id)
    l2 = make_link(event_id=event_id)

    async with uow:
        await uow.scanner_links.save(l1)
        await uow.scanner_links.save(l2)
        await uow.commit()

    uc = ListScannerLinksUseCase(_uow=uow)
    result = await uc.execute(event_id=event_id)
    assert len(result) == 2


# ─── ActivateScannerLinkUseCase ───────────────────────────────────────────────

async def test_activate_link(uow):
    link = make_link()
    async with uow:
        await uow.scanner_links.save(link)
        await uow.commit()

    uc = ActivateScannerLinkUseCase(_uow=uow)
    dto = await uc.execute(token=link.token)

    assert dto.activated_at is not None
    assert dto.expires_at is not None
    assert dto.is_active is True


async def test_activate_link_not_found(uow):
    uc = ActivateScannerLinkUseCase(_uow=uow)
    with pytest.raises(NotFoundError):
        await uc.execute(token="nonexistent")


async def test_activate_same_link_twice_returns_same_session(uow):
    link = make_link()
    async with uow:
        await uow.scanner_links.save(link)
        await uow.commit()

    uc = ActivateScannerLinkUseCase(_uow=uow)
    dto1 = await uc.execute(token=link.token)
    dto2 = await uc.execute(token=link.token)

    assert dto1.activated_at == dto2.activated_at
    assert dto1.expires_at == dto2.expires_at


async def test_activate_expired_link_raises(uow):
    past = datetime.now(UTC) - timedelta(hours=4)
    link = make_link(
        activated_at=past,
        expires_at=past + timedelta(hours=SESSION_DURATION_HOURS),
    )
    async with uow:
        await uow.scanner_links.save(link)
        await uow.commit()

    uc = ActivateScannerLinkUseCase(_uow=uow)
    with pytest.raises(ScannerLinkExpiredError):
        await uc.execute(token=link.token)


# ─── ScanWithSessionUseCase ───────────────────────────────────────────────────

async def test_scan_with_active_session(uow):
    event_id = uuid4()
    now = datetime.now(UTC)
    link = make_link(
        event_id=event_id,
        activated_at=now,
        expires_at=now + timedelta(hours=SESSION_DURATION_HOURS),
    )
    ticket = make_ticket(event_id=event_id)

    async with uow:
        await uow.scanner_links.save(link)
        await uow.tickets.save(ticket)
        await uow.commit()

    uc = ScanWithSessionUseCase(_uow=uow)
    result = await uc.execute(token=link.token, qr_token=ticket.qr_token)

    assert result.is_used is True
    assert result.used_at is not None


async def test_scan_inactive_session_raises(uow):
    link = make_link()  # не активирована
    ticket = make_ticket(event_id=link.event_id)

    async with uow:
        await uow.scanner_links.save(link)
        await uow.tickets.save(ticket)
        await uow.commit()

    uc = ScanWithSessionUseCase(_uow=uow)
    with pytest.raises(ScannerSessionInactiveError):
        await uc.execute(token=link.token, qr_token=ticket.qr_token)


async def test_scan_wrong_event_raises(uow):
    now = datetime.now(UTC)
    link = make_link(
        activated_at=now,
        expires_at=now + timedelta(hours=SESSION_DURATION_HOURS),
    )
    ticket = make_ticket(event_id=uuid4())  # другое событие

    async with uow:
        await uow.scanner_links.save(link)
        await uow.tickets.save(ticket)
        await uow.commit()

    uc = ScanWithSessionUseCase(_uow=uow)
    with pytest.raises(TicketWrongEventError):
        await uc.execute(token=link.token, qr_token=ticket.qr_token)


async def test_scan_nonexistent_token_raises(uow):
    uc = ScanWithSessionUseCase(_uow=uow)
    with pytest.raises(NotFoundError):
        await uc.execute(token="nonexistent", qr_token="qr")


async def test_scan_nonexistent_ticket_raises(uow):
    now = datetime.now(UTC)
    link = make_link(
        activated_at=now,
        expires_at=now + timedelta(hours=SESSION_DURATION_HOURS),
    )
    async with uow:
        await uow.scanner_links.save(link)
        await uow.commit()

    uc = ScanWithSessionUseCase(_uow=uow)
    with pytest.raises(NotFoundError):
        await uc.execute(token=link.token, qr_token="nonexistent_qr")


# ─── CreateScannerLinkUseCase с name ─────────────────────────────────────────

async def test_create_link_with_name(uow):
    event_id = uuid4()
    organizer_id = uuid4()
    uc = CreateScannerLinkUseCase(_uow=uow)
    dto = await uc.execute(event_id=event_id, organizer_id=organizer_id, name="Волонтёр Иван")

    assert dto.name == "Волонтёр Иван"
    # Убеждаемся, что имя сохранилось в БД
    async with uow:
        found = await uow.scanner_links.get_by_token(dto.token)
    assert found.name == "Волонтёр Иван"


async def test_create_link_without_name(uow):
    uc = CreateScannerLinkUseCase(_uow=uow)
    dto = await uc.execute(event_id=uuid4(), organizer_id=uuid4())
    assert dto.name is None


# ─── get_by_id ────────────────────────────────────────────────────────────────

async def test_get_by_id(uow):
    link = make_link()
    async with uow:
        await uow.scanner_links.save(link)
        await uow.commit()

    async with uow:
        found = await uow.scanner_links.get_by_id(link.id)
    assert found is not None
    assert found.id == link.id


async def test_get_by_id_nonexistent(uow):
    async with uow:
        result = await uow.scanner_links.get_by_id(uuid4())
    assert result is None


# ─── DeactivateScannerLinkUseCase ─────────────────────────────────────────────

async def test_deactivate_active_link(uow):
    now = datetime.now(UTC)
    event_id = uuid4()
    link = make_link(
        event_id=event_id,
        activated_at=now,
        expires_at=now + timedelta(hours=SESSION_DURATION_HOURS),
    )
    async with uow:
        await uow.scanner_links.save(link)
        await uow.commit()

    uc = DeactivateScannerLinkUseCase(_uow=uow)
    dto = await uc.execute(link_id=link.id, event_id=event_id)

    assert dto.is_active is False
    async with uow:
        found = await uow.scanner_links.get_by_id(link.id)
    assert found.is_active is False


async def test_deactivate_already_inactive_link(uow):
    event_id = uuid4()
    link = make_link(event_id=event_id)  # не активирована
    async with uow:
        await uow.scanner_links.save(link)
        await uow.commit()

    uc = DeactivateScannerLinkUseCase(_uow=uow)
    dto = await uc.execute(link_id=link.id, event_id=event_id)
    assert dto.is_active is False


async def test_deactivate_link_not_found(uow):
    uc = DeactivateScannerLinkUseCase(_uow=uow)
    with pytest.raises(NotFoundError):
        await uc.execute(link_id=uuid4(), event_id=uuid4())


async def test_deactivate_wrong_event_raises(uow):
    event_id = uuid4()
    link = make_link(event_id=event_id)
    async with uow:
        await uow.scanner_links.save(link)
        await uow.commit()

    uc = DeactivateScannerLinkUseCase(_uow=uow)
    with pytest.raises(NotFoundError):
        await uc.execute(link_id=link.id, event_id=uuid4())


# ─── ScanWithSessionUseCase: scanned_by ───────────────────────────────────────

async def test_scan_with_session_sets_scanned_by(uow):
    event_id = uuid4()
    now = datetime.now(UTC)
    link = make_link(
        event_id=event_id,
        name="Маша",
        activated_at=now,
        expires_at=now + timedelta(hours=SESSION_DURATION_HOURS),
    )
    ticket = make_ticket(event_id=event_id)

    async with uow:
        await uow.scanner_links.save(link)
        await uow.tickets.save(ticket)
        await uow.commit()

    uc = ScanWithSessionUseCase(_uow=uow)
    result = await uc.execute(token=link.token, qr_token=ticket.qr_token)

    assert result.scanned_by == "Маша"
    async with uow:
        found = await uow.tickets.get_by_id(ticket.id)
    assert found.scanned_by == "Маша"


async def test_scan_with_session_no_name_leaves_scanned_by_none(uow):
    event_id = uuid4()
    now = datetime.now(UTC)
    link = make_link(
        event_id=event_id,
        activated_at=now,
        expires_at=now + timedelta(hours=SESSION_DURATION_HOURS),
    )
    ticket = make_ticket(event_id=event_id)

    async with uow:
        await uow.scanner_links.save(link)
        await uow.tickets.save(ticket)
        await uow.commit()

    uc = ScanWithSessionUseCase(_uow=uow)
    result = await uc.execute(token=link.token, qr_token=ticket.qr_token)

    assert result.scanned_by is None
