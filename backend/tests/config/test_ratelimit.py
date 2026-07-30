"""RedisRateLimiter: fixed-window логика — без реального Redis (фейк incr/expire)."""

import pytest

from show2go.config.ratelimit import RateLimitError, RedisRateLimiter


class FakeRedis:
    """incr/expire в памяти — ровно то, что использует лимитер."""

    def __init__(self) -> None:
        self.counters: dict[str, int] = {}
        self.expirations: dict[str, int] = {}

    async def incr(self, key: str) -> int:
        self.counters[key] = self.counters.get(key, 0) + 1
        return self.counters[key]

    async def expire(self, key: str, seconds: int) -> None:
        self.expirations[key] = seconds


async def test_under_then_over_limit() -> None:
    redis = FakeRedis()
    limiter = RedisRateLimiter(_redis=redis)

    await limiter.hit("auth:login:a@b.ru", limit=2, window_seconds=60)
    await limiter.hit("auth:login:a@b.ru", limit=2, window_seconds=60)
    with pytest.raises(RateLimitError):
        await limiter.hit("auth:login:a@b.ru", limit=2, window_seconds=60)


async def test_expire_set_only_on_first_hit() -> None:
    redis = FakeRedis()
    limiter = RedisRateLimiter(_redis=redis)

    await limiter.hit("k", limit=10, window_seconds=300)
    await limiter.hit("k", limit=10, window_seconds=300)

    assert redis.expirations == {"ratelimit:k": 300}
    assert redis.counters["ratelimit:k"] == 2


async def test_keys_are_isolated() -> None:
    redis = FakeRedis()
    limiter = RedisRateLimiter(_redis=redis)

    await limiter.hit("auth:login:a@b.ru", limit=1, window_seconds=60)
    # другой ключ — свой счётчик, лимит не задет
    await limiter.hit("auth:login:x@y.ru", limit=1, window_seconds=60)
    with pytest.raises(RateLimitError):
        await limiter.hit("auth:login:a@b.ru", limit=1, window_seconds=60)
