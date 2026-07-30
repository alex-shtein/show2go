"""Dishka-провайдеры event-service."""

from dishka import Provider, Scope, provide
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from show2go.modules.event.application.use_cases.event import (
    ApproveModerationUseCase,
    CountEventsUseCase,
    CreateEventUseCase,
    DeleteEventUseCase,
    GetEventUseCase,
    GetEventsByIdsUseCase,
    GetEventsUseCase,
    GetModerationHistoryUseCase,
    GetOrganizerEventsUseCase,
    GetPendingModerationEventsUseCase,
    PublishEventUseCase,
    RejectModerationUseCase,
    ReleaseSlotUseCase,
    ReserveSlotUseCase,
    UpdateEventUseCase,
)
from show2go.modules.event.application.use_cases.favorite import (
    AddFavoriteUseCase,
    CheckFavoritesUseCase,
    GetFavoriteEventsUseCase,
    GetFavoritesUseCase,
    RemoveFavoriteUseCase,
)
from show2go.modules.event.application.use_cases.platform import (
    GetPlatformCashbackUseCase,
    GetPlatformCommissionUseCase,
    SetPlatformCashbackUseCase,
    SetPlatformCommissionUseCase,
)
from show2go.config.settings import Settings
from show2go.modules.event.infrastructure.cache.redis import RedisCacheClient
from show2go.modules.event.infrastructure.db.uow import SqlAlchemyUoW

class UoWProvider(Provider):
    @provide(scope=Scope.REQUEST)
    def get_uow(self, session: AsyncSession) -> SqlAlchemyUoW:
        return SqlAlchemyUoW(_session=session)


class InfrastructureProvider(Provider):
    @provide(scope=Scope.APP)
    def get_cache(self, redis: Redis) -> RedisCacheClient:
        # Префикс изоляции ключей модуля в общем Redis.
        return RedisCacheClient(_redis=redis, _prefix="event:")


class UseCaseProvider(Provider):
    @provide(scope=Scope.REQUEST)
    def get_create_event(self, uow: SqlAlchemyUoW) -> CreateEventUseCase:
        return CreateEventUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_publish_event(self, uow: SqlAlchemyUoW) -> PublishEventUseCase:
        return PublishEventUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_reserve_slot(self, uow: SqlAlchemyUoW) -> ReserveSlotUseCase:
        return ReserveSlotUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_release_slot(self, uow: SqlAlchemyUoW) -> ReleaseSlotUseCase:
        return ReleaseSlotUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_approve_moderation(self, uow: SqlAlchemyUoW) -> ApproveModerationUseCase:
        return ApproveModerationUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_reject_moderation(self, uow: SqlAlchemyUoW) -> RejectModerationUseCase:
        return RejectModerationUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_get_event(self, uow: SqlAlchemyUoW) -> GetEventUseCase:
        return GetEventUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_get_events_by_ids(self, uow: SqlAlchemyUoW) -> GetEventsByIdsUseCase:
        return GetEventsByIdsUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_get_events(self, uow: SqlAlchemyUoW) -> GetEventsUseCase:
        return GetEventsUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_count_events(self, uow: SqlAlchemyUoW) -> CountEventsUseCase:
        return CountEventsUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_organizer_events(self, uow: SqlAlchemyUoW) -> GetOrganizerEventsUseCase:
        return GetOrganizerEventsUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_update_event(self, uow: SqlAlchemyUoW) -> UpdateEventUseCase:
        return UpdateEventUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_delete_event(self, uow: SqlAlchemyUoW) -> DeleteEventUseCase:
        return DeleteEventUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_pending_moderation(self, uow: SqlAlchemyUoW) -> GetPendingModerationEventsUseCase:
        return GetPendingModerationEventsUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_moderation_history(self, uow: SqlAlchemyUoW) -> GetModerationHistoryUseCase:
        return GetModerationHistoryUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_add_favorite(self, uow: SqlAlchemyUoW) -> AddFavoriteUseCase:
        return AddFavoriteUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_remove_favorite(self, uow: SqlAlchemyUoW) -> RemoveFavoriteUseCase:
        return RemoveFavoriteUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_get_favorites(self, uow: SqlAlchemyUoW) -> GetFavoritesUseCase:
        return GetFavoritesUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_favorite_events(self, uow: SqlAlchemyUoW) -> GetFavoriteEventsUseCase:
        return GetFavoriteEventsUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_check_favorites(self, uow: SqlAlchemyUoW) -> CheckFavoritesUseCase:
        return CheckFavoritesUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_cashback(self, uow: SqlAlchemyUoW, cache: RedisCacheClient) -> GetPlatformCashbackUseCase:
        return GetPlatformCashbackUseCase(_uow=uow, _cache=cache)

    @provide(scope=Scope.REQUEST)
    def set_cashback(self, uow: SqlAlchemyUoW, cache: RedisCacheClient) -> SetPlatformCashbackUseCase:
        return SetPlatformCashbackUseCase(_uow=uow, _cache=cache)

    @provide(scope=Scope.REQUEST)
    def get_commission(self, uow: SqlAlchemyUoW, cache: RedisCacheClient) -> GetPlatformCommissionUseCase:
        return GetPlatformCommissionUseCase(_uow=uow, _cache=cache)

    @provide(scope=Scope.REQUEST)
    def set_commission(self, uow: SqlAlchemyUoW, cache: RedisCacheClient) -> SetPlatformCommissionUseCase:
        return SetPlatformCommissionUseCase(_uow=uow, _cache=cache)


def get_providers() -> list:
    return [UoWProvider(), InfrastructureProvider(), UseCaseProvider()]
