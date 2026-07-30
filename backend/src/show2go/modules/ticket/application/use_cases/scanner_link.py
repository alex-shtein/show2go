"""Use cases для сканер-ссылок."""

import secrets
from dataclasses import dataclass
from typing import final
from uuid import UUID, uuid4

from show2go.modules.ticket.application.exceptions import NotFoundError
from show2go.modules.ticket.application.dtos.ticket import ScannerLinkDTO, TicketDTO
from show2go.modules.ticket.application.interfaces.uow import UnitOfWorkProtocol
from show2go.modules.ticket.domain.entities.scanner_link import ScannerLinkEntity


def _to_dto(link: ScannerLinkEntity) -> ScannerLinkDTO:
    return ScannerLinkDTO(
        id=link.id,
        event_id=link.event_id,
        organizer_id=link.organizer_id,
        token=link.token,
        name=link.name,
        activated_at=link.activated_at,
        expires_at=link.expires_at,
        created_at=link.created_at,
        is_active=link.is_active,
    )


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class CreateScannerLinkUseCase:
    _uow: UnitOfWorkProtocol

    async def execute(self, event_id: UUID, organizer_id: UUID, name: str | None = None) -> ScannerLinkDTO:
        link = ScannerLinkEntity(
            id=uuid4(),
            event_id=event_id,
            organizer_id=organizer_id,
            token=secrets.token_hex(32),
            name=name,
        )
        async with self._uow as uow:
            await uow.scanner_links.save(link)
            await uow.commit()
        return _to_dto(link)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ListScannerLinksUseCase:
    _uow: UnitOfWorkProtocol

    async def execute(self, event_id: UUID) -> list[ScannerLinkDTO]:
        async with self._uow as uow:
            links = await uow.scanner_links.get_by_event(event_id)
        return [_to_dto(link) for link in links]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ActivateScannerLinkUseCase:
    _uow: UnitOfWorkProtocol

    async def execute(self, token: str) -> ScannerLinkDTO:

        async with self._uow as uow:
            link = await uow.scanner_links.get_by_token(token)
            if link is None:
                raise NotFoundError("Ссылка не найдена")

            activated = link.activate()

            if activated is not link:
                await uow.scanner_links.update(activated)
                await uow.commit()
            else:
                activated = link

        return _to_dto(activated)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class DeactivateScannerLinkUseCase:
    _uow: UnitOfWorkProtocol

    async def execute(self, link_id: UUID, event_id: UUID) -> ScannerLinkDTO:

        async with self._uow as uow:
            link = await uow.scanner_links.get_by_id(link_id)
            if link is None or link.event_id != event_id:
                raise NotFoundError("Ссылка не найдена")

            deactivated = link.deactivate()
            if deactivated is not link:
                await uow.scanner_links.update(deactivated)
                await uow.commit()
            else:
                deactivated = link

        return _to_dto(deactivated)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ScanWithSessionUseCase:
    _uow: UnitOfWorkProtocol

    async def execute(self, token: str, qr_token: str) -> TicketDTO:
        from show2go.modules.ticket.domain.exceptions import ScannerSessionInactiveError, TicketAlreadyUsedError, TicketWrongEventError

        async with self._uow as uow:
            link = await uow.scanner_links.get_by_token(token)
            if link is None:
                raise NotFoundError("Ссылка не найдена")
            if not link.is_active:
                raise ScannerSessionInactiveError("Сессия сканера не активна или истекла")

            ticket = await uow.tickets.get_by_qr_token(qr_token)
            if ticket is None:
                raise NotFoundError("Билет не найден")
            if ticket.event_id != link.event_id:
                raise TicketWrongEventError("Билет не относится к этому событию")

            updated = ticket.mark_used(scanned_by=link.name)
            await uow.tickets.update(updated)
            await uow.commit()

        from show2go.modules.ticket.application.use_cases.ticket import _to_dto as ticket_to_dto
        return ticket_to_dto(updated)
