"""Репозиторий тарифов — реализация на SQLAlchemy."""

from dataclasses import dataclass
from typing import final
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from show2go.modules.event.domain.entities.ticket_tier import TicketTierEntity
from show2go.modules.event.infrastructure.db.mappers.ticket_tier import TicketTierMapper
from show2go.modules.event.infrastructure.db.models.ticket_tier import TicketTierModel


@final
@dataclass(slots=True, kw_only=True)
class PostgresTicketTierRepository:
    _session: AsyncSession

    async def get_by_id(self, tier_id: UUID) -> TicketTierEntity | None:
        model = await self._session.get(TicketTierModel, tier_id)
        return TicketTierMapper.to_entity(model) if model else None

    async def get_by_id_for_update(self, tier_id: UUID) -> TicketTierEntity | None:
        result = await self._session.execute(
            select(TicketTierModel).where(TicketTierModel.id == tier_id).with_for_update()
        )
        model = result.scalar_one_or_none()
        return TicketTierMapper.to_entity(model) if model else None

    async def get_by_event_id(self, event_id: UUID) -> list[TicketTierEntity]:
        result = await self._session.execute(
            select(TicketTierModel)
            .where(TicketTierModel.event_id == event_id)
            .order_by(TicketTierModel.created_at)
        )
        return [TicketTierMapper.to_entity(m) for m in result.scalars().all()]

    async def count_by_event_ids(self, event_ids: list[UUID]) -> dict[UUID, int]:
        """Сколько тарифов у каждого события — одним запросом (для списков билетов)."""
        if not event_ids:
            return {}
        result = await self._session.execute(
            select(TicketTierModel.event_id, func.count(TicketTierModel.id))
            .where(TicketTierModel.event_id.in_(event_ids))
            .group_by(TicketTierModel.event_id)
        )
        return {event_id: count for event_id, count in result.all()}

    async def save(self, tier: TicketTierEntity) -> None:
        model = TicketTierMapper.to_model(tier)
        self._session.add(model)

    async def save_many(self, tiers: list[TicketTierEntity]) -> None:
        for tier in tiers:
            self._session.add(TicketTierMapper.to_model(tier))

    async def update(self, tier: TicketTierEntity) -> None:
        model = await self._session.get(TicketTierModel, tier.id)
        if model is None:
            return
        model.name = tier.name
        model.description = tier.description
        model.price = tier.price
        model.total = tier.total
        model.left = tier.left
        model.is_open = tier.is_open
