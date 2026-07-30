"""Центральный rate limit на Redis (fixed-window счётчик на пользователя+действие).

Ключ задаёт вызывающий (`auth:login:{email}` и т.п.). Превышение → `RateLimitError` → 429.
"""

from dataclasses import dataclass
from typing import Protocol, final

import structlog
from dishka import Provider, Scope, provide
from redis.asyncio import Redis

logger = structlog.get_logger(__name__)


class RateLimitError(Exception):
    """Превышен лимит запросов."""


class RateLimiterProtocol(Protocol):
    """Ограничитель частоты."""

    async def hit(self, key: str, limit: int, window_seconds: int) -> None:
        """Учитывает обращение; при превышении лимита в окне → RateLimitError."""
        ...


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class RedisRateLimiter:
    """Fixed-window: INCR ключа + EXPIRE на первом обращении окна."""

    _redis: Redis

    async def hit(self, key: str, limit: int, window_seconds: int) -> None:
        """Инкрементит счётчик окна; > limit → RateLimitError."""
        full_key = f"ratelimit:{key}"
        count = await self._redis.incr(full_key)
        if count == 1:
            await self._redis.expire(full_key, window_seconds)
        if count > limit:
            logger.info("rate_limit_exceeded", key=key, count=count, limit=limit)
            raise RateLimitError("Слишком много запросов, попробуйте позже")


class RateLimiterProvider(Provider):
    """Единый rate limiter на центральном Redis."""

    @provide(scope=Scope.APP)
    def get_rate_limiter(self, redis: Redis) -> RateLimiterProtocol:
        return RedisRateLimiter(_redis=redis)
