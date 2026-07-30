"""Центральный провайдер Redis: один пул на весь процесс.

Изоляция модулей — через префиксы ключей, которые модули задают сами
(`auth:`, `event:` и т.д.), а не через отдельные подключения.
"""

from redis.asyncio import Redis
from dishka import Provider, Scope, provide

from show2go.config.settings import Settings


class RedisProvider(Provider):
    """Единый Redis-клиент для всех модулей."""

    @provide(scope=Scope.APP)
    def get_redis(self, settings: Settings) -> Redis:
        return Redis.from_url(settings.redis_url, decode_responses=False)
