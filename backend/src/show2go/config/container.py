"""Сборка единого Dishka-контейнера.

Центральные провайдеры (Settings, БД, Redis) + провайдеры всех модулей.
container.py только СОБИРАЕТ провайдеры модулей через их get_providers(),
не заглядывая внутрь модулей.
"""

from dishka import AsyncContainer, Provider, Scope, make_async_container, provide

from show2go.config.database import DatabaseProvider
from show2go.config.ratelimit import RateLimiterProvider
from show2go.config.redis import RedisProvider
from show2go.config.settings import Settings

from show2go.modules.account import providers as account_providers
from show2go.modules.admin import providers as admin_providers
from show2go.modules.auth import providers as auth_providers
from show2go.modules.event import providers as event_providers
from show2go.modules.finance import providers as finance_providers
from show2go.modules.ticket import providers as ticket_providers


class SettingsProvider(Provider):
    """Единый Settings на весь процесс."""

    @provide(scope=Scope.APP)
    def get_settings(self) -> Settings:
        return Settings()


def collect_providers() -> list[Provider]:
    """Центральные провайдеры + провайдеры каждого модуля."""
    providers: list[Provider] = [
        SettingsProvider(),
        DatabaseProvider(),
        RedisProvider(),
        RateLimiterProvider(),
    ]
    for module in (
        account_providers,
        auth_providers,
        event_providers,
        finance_providers,
        ticket_providers,
        admin_providers,
    ):
        providers.extend(module.get_providers())
    return providers


def build_container() -> AsyncContainer:
    """Создаёт асинхронный контейнер со всеми провайдерами."""
    return make_async_container(*collect_providers())
