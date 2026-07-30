"""Use cases настроек платформы."""

from dataclasses import dataclass
from typing import final

import structlog

from show2go.modules.event.application.interfaces.cache import CacheProtocol
from show2go.modules.event.application.interfaces.uow import UoWProtocol

logger = structlog.get_logger(__name__)

_CASHBACK_CACHE_KEY = "cashback"
_CASHBACK_CACHE_TTL = 60
_COMMISSION_CACHE_KEY = "commission"
_COMMISSION_CACHE_TTL = 60


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetPlatformCashbackUseCase:
    """Возвращает глобальный процент кэшбека (с кэшом в Redis)."""

    _uow: UoWProtocol
    _cache: CacheProtocol

    async def execute(self) -> int:
        cached = await self._cache.get(_CASHBACK_CACHE_KEY)
        if cached is not None:
            return int(cached)
        async with self._uow as uow:
            percent = await uow.platform_settings.get()
        await self._cache.set(_CASHBACK_CACHE_KEY, str(percent), ttl=_CASHBACK_CACHE_TTL)
        return percent


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class SetPlatformCashbackUseCase:
    """Устанавливает глобальный процент кэшбека и инвалидирует кэш."""

    _uow: UoWProtocol
    _cache: CacheProtocol

    async def execute(self, percent: int) -> None:
        async with self._uow as uow:
            await uow.platform_settings.set(percent)
            await uow.commit()
        await self._cache.delete(_CASHBACK_CACHE_KEY)
        logger.info("cashback_updated", percent=percent)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetPlatformCommissionUseCase:
    """Возвращает процент комиссии площадки (с кэшом в Redis)."""

    _uow: UoWProtocol
    _cache: CacheProtocol

    async def execute(self) -> int:
        cached = await self._cache.get(_COMMISSION_CACHE_KEY)
        if cached is not None:
            return int(cached)
        async with self._uow as uow:
            percent = await uow.platform_settings.get_commission()
        await self._cache.set(_COMMISSION_CACHE_KEY, str(percent), ttl=_COMMISSION_CACHE_TTL)
        return percent


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class SetPlatformCommissionUseCase:
    """Устанавливает процент комиссии площадки и инвалидирует кэш."""

    _uow: UoWProtocol
    _cache: CacheProtocol

    async def execute(self, percent: int) -> None:
        async with self._uow as uow:
            await uow.platform_settings.set_commission(percent)
            await uow.commit()
        await self._cache.delete(_COMMISSION_CACHE_KEY)
        logger.info("commission_updated", percent=percent)
