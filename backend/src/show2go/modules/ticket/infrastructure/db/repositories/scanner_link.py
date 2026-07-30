"""Репозиторий сканер-ссылок."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from show2go.modules.ticket.domain.entities.scanner_link import ScannerLinkEntity
from show2go.modules.ticket.infrastructure.db.mappers.scanner_link import ScannerLinkMapper
from show2go.modules.ticket.infrastructure.db.models.scanner_link import ScannerLinkModel


class ScannerLinkRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, link_id: UUID) -> ScannerLinkEntity | None:
        result = await self._session.execute(
            select(ScannerLinkModel).where(ScannerLinkModel.id == link_id)
        )
        model = result.scalar_one_or_none()
        return ScannerLinkMapper.to_entity(model) if model else None

    async def get_by_token(self, token: str) -> ScannerLinkEntity | None:
        result = await self._session.execute(
            select(ScannerLinkModel).where(ScannerLinkModel.token == token)
        )
        model = result.scalar_one_or_none()
        return ScannerLinkMapper.to_entity(model) if model else None

    async def get_by_event(self, event_id: UUID) -> list[ScannerLinkEntity]:
        result = await self._session.execute(
            select(ScannerLinkModel)
            .where(ScannerLinkModel.event_id == event_id)
            .order_by(ScannerLinkModel.created_at.desc())
        )
        return [ScannerLinkMapper.to_entity(m) for m in result.scalars().all()]

    async def save(self, link: ScannerLinkEntity) -> None:
        self._session.add(ScannerLinkMapper.to_model(link))

    async def update(self, link: ScannerLinkEntity) -> None:
        await self._session.merge(ScannerLinkMapper.to_model(link))
