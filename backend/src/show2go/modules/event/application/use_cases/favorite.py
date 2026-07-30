"""Use cases избранных событий (тонкий CRUD: работаем с ORM-моделью напрямую, без entity/DTO)."""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import final
from uuid import UUID, uuid4

import structlog

from show2go.modules.event.application.exceptions import NotFoundError

from show2go.modules.event.application.dtos.event import EventDTO
from show2go.modules.event.application.interfaces.uow import UoWProtocol
from show2go.modules.event.application.use_cases.event import _to_dto as _event_to_dto
from show2go.modules.event.infrastructure.db.models.favorite import FavoriteModel

logger = structlog.get_logger(__name__)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class AddFavoriteUseCase:
    _uow: UoWProtocol

    async def execute(self, account_id: UUID, event_id: UUID) -> FavoriteModel:
        async with self._uow as uow:
            event = await uow.events.get_by_id(event_id)
            if event is None:
                raise NotFoundError(f"Событие {event_id} не найдено")
            existing = await uow.favorites.get_by_account_and_event(account_id, event_id)
            if existing is not None:
                return existing
            favorite = FavoriteModel(
                id=uuid4(),
                account_id=account_id,
                event_id=event_id,
                created_at=datetime.now(UTC),
            )
            await uow.favorites.save(favorite)
            await uow.commit()
            logger.info("favorite_added", account_id=str(account_id), event_id=str(event_id))
            return favorite


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class RemoveFavoriteUseCase:
    _uow: UoWProtocol

    async def execute(self, account_id: UUID, event_id: UUID) -> None:
        async with self._uow as uow:
            existing = await uow.favorites.get_by_account_and_event(account_id, event_id)
            if existing is None:
                return
            await uow.favorites.delete(existing.id)
            await uow.commit()
            logger.info("favorite_removed", account_id=str(account_id), event_id=str(event_id))


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetFavoritesUseCase:
    _uow: UoWProtocol

    async def execute(self, account_id: UUID) -> list[FavoriteModel]:
        async with self._uow as uow:
            return await uow.favorites.get_by_account(account_id)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetFavoriteEventsUseCase:
    _uow: UoWProtocol

    async def execute(self, account_id: UUID, limit: int = 20, offset: int = 0) -> list[EventDTO]:
        now = datetime.now(UTC)
        async with self._uow as uow:
            event_ids = await uow.favorites.get_event_ids_by_account(
                account_id, limit=limit, offset=offset
            )
            events = []
            for event_id in event_ids:
                event = await uow.events.get_by_id(event_id)
                if event is not None and event.starts_at and event.starts_at > now:
                    tiers = await uow.tiers.get_by_event_id(event_id)
                    events.append(_event_to_dto(event, tiers))
            return events


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class CheckFavoritesUseCase:
    """Проверка статуса избранного по списку событий (показанной странице)."""

    _uow: UoWProtocol

    async def execute(self, account_id: UUID, event_ids: list[UUID]) -> list[UUID]:
        async with self._uow as uow:
            return await uow.favorites.get_favorited_ids_among(account_id, event_ids)
