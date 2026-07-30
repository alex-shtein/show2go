"""Репозиторий событий — реализация на SQLAlchemy."""

from dataclasses import dataclass
from typing import final
from uuid import UUID

from datetime import UTC, datetime

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from show2go.modules.event.domain.entities.event import EventEntity
from show2go.modules.event.domain.value_objects.enums import EventStatus, ModerationStatus
from show2go.modules.event.infrastructure.db.mappers.event import EventMapper
from show2go.modules.event.infrastructure.db.models.event import EventModel


@final
@dataclass(slots=True, kw_only=True)
class PostgresEventRepository:
    _session: AsyncSession

    async def get_by_id(self, event_id: UUID) -> EventEntity | None:
        model = await self._session.get(EventModel, event_id)
        return EventMapper.to_entity(model) if model else None

    async def get_by_ids(self, event_ids: list[UUID]) -> list[EventEntity]:
        if not event_ids:
            return []
        result = await self._session.execute(
            select(EventModel).where(EventModel.id.in_(event_ids))
        )
        return [EventMapper.to_entity(m) for m in result.scalars().all()]

    async def get_by_id_for_update(self, event_id: UUID) -> EventEntity | None:
        result = await self._session.execute(
            select(EventModel).where(EventModel.id == event_id).with_for_update()
        )
        model = result.scalar_one_or_none()
        return EventMapper.to_entity(model) if model else None

    async def get_by_organizer(
        self, organizer_id: UUID, limit: int = 20, offset: int = 0
    ) -> list[EventEntity]:
        result = await self._session.execute(
            select(EventModel)
            .where(EventModel.organizer_id == organizer_id)
            .order_by(EventModel.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return [EventMapper.to_entity(m) for m in result.scalars().all()]

    async def get_published(
        self,
        city: str | None = None,
        category: str | None = None,
        search: str | None = None,
        limit: int = 20,
        offset: int = 0,
        organizer_id: UUID | None = None,
    ) -> list[EventEntity]:
        now = datetime.now(UTC)
        query = (
            select(EventModel)
            .where(EventModel.status == EventStatus.PUBLISHED)
            .where(EventModel.starts_at > now)
            .order_by(EventModel.starts_at.asc())
        )
        if city is not None:
            query = query.where(EventModel.city == city)
        if category is not None:
            query = query.where(EventModel.categories.contains([category]))
        if search is not None:
            query = query.where(EventModel.title.ilike(f"%{search}%"))
        if organizer_id is not None:
            query = query.where(EventModel.organizer_id == organizer_id)
        query = query.limit(limit).offset(offset)
        result = await self._session.execute(query)
        return [EventMapper.to_entity(m) for m in result.scalars().all()]

    async def count_published(
        self,
        city: str | None = None,
        category: str | None = None,
        search: str | None = None,
    ) -> int:
        now = datetime.now(UTC)
        query = (
            select(func.count()).select_from(EventModel)
            .where(EventModel.status == EventStatus.PUBLISHED)
            .where(EventModel.starts_at > now)
        )
        if city is not None:
            query = query.where(EventModel.city == city)
        if category is not None:
            query = query.where(EventModel.categories.contains([category]))
        if search is not None:
            query = query.where(EventModel.title.ilike(f"%{search}%"))
        result = await self._session.execute(query)
        return result.scalar_one()

    async def get_pending_moderation(self, limit: int = 20, offset: int = 0) -> list[EventEntity]:
        result = await self._session.execute(
            select(EventModel)
            .where(EventModel.moderation_status == ModerationStatus.PENDING_REVIEW)
            .order_by(EventModel.created_at.asc())
            .limit(limit)
            .offset(offset)
        )
        return [EventMapper.to_entity(m) for m in result.scalars().all()]

    async def get_moderation_history(self, limit: int = 20, offset: int = 0) -> list[EventEntity]:
        result = await self._session.execute(
            select(EventModel)
            .where(EventModel.moderation_status.in_([ModerationStatus.APPROVED, ModerationStatus.REJECTED]))
            .order_by(EventModel.reviewed_at.desc().nullslast())
            .limit(limit)
            .offset(offset)
        )
        return [EventMapper.to_entity(m) for m in result.scalars().all()]

    async def save(self, event: EventEntity) -> None:
        self._session.add(EventMapper.to_model(event))

    async def delete(self, event_id: UUID) -> None:
        await self._session.execute(delete(EventModel).where(EventModel.id == event_id))

    async def update(self, event: EventEntity) -> None:
        model = await self._session.get(EventModel, event.id)
        if model is None:
            return
        updated = EventMapper.to_model(event)
        model.title = updated.title
        model.description = updated.description
        model.categories = updated.categories
        model.venue_address = updated.venue_address
        model.city = updated.city
        model.starts_at = updated.starts_at
        model.status = updated.status
        model.moderation_status = updated.moderation_status
        model.moderation_type = updated.moderation_type
        model.poster_urls = updated.poster_urls
        model.age_restriction = updated.age_restriction
        model.cashback_percent = updated.cashback_percent
        model.pending_data = updated.pending_data
        model.reviewed_by = updated.reviewed_by
        model.reviewed_at = updated.reviewed_at
        model.rejection_reason = updated.rejection_reason
