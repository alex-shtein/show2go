"""Composition root: сборка единого Litestar-приложения из всех модулей."""

from collections.abc import AsyncIterator
import asyncio
from contextlib import asynccontextmanager

import structlog
from dishka import make_async_container
from dishka.integrations.litestar import LitestarProvider, setup_dishka
from litestar import Litestar, Request, Response, get
from litestar.config.cors import CORSConfig
from litestar.openapi import OpenAPIConfig
from litestar.plugins.pydantic import PydanticPlugin
from litestar.status_codes import (
    HTTP_400_BAD_REQUEST,
    HTTP_404_NOT_FOUND,
    HTTP_409_CONFLICT,
    HTTP_429_TOO_MANY_REQUESTS,
)

from show2go.config.container import collect_providers
from show2go.config.logging import setup_logging
from show2go.config.ratelimit import RateLimitError
from show2go.config.security import AuthMiddleware, CorrelationIdMiddleware
from show2go.config.settings import Settings
from show2go.modules.auth.infrastructure.auth.jwt_service import JWTService

# routers модулей
from show2go.modules.auth.presentation.api.rest.v1 import routers as auth_routers
from show2go.modules.account.presentation.api.rest.v1 import routers as account_routers
from show2go.modules.event.presentation.api.rest.v1 import routers as event_routers
from show2go.modules.finance.presentation.api.rest.v1 import routers as finance_routers
from show2go.modules.ticket.presentation.api.rest.v1 import routers as ticket_routers
from show2go.modules.admin.presentation.api.rest.v1 import routers as admin_routers

# exception handlers модулей
from show2go.modules.auth.presentation.api.rest.error_handling import setup_exception_handlers as auth_eh
from show2go.modules.account.presentation.api.rest.error_handling import setup_exception_handlers as account_eh
from show2go.modules.event.presentation.api.rest.error_handling import setup_exception_handlers as event_eh
from show2go.modules.finance.presentation.api.rest.error_handling import setup_exception_handlers as finance_eh

# исключения ticket/admin — их обработчики держим инлайн (у модулей нет своего error_handling)
from show2go.modules.admin.application.exceptions import (
    ConflictError as AdminConflictError,
    NotFoundError as AdminNotFoundError,
    ValidationError as AdminValidationError,
)
from show2go.modules.ticket.application.exceptions import (
    ConflictError as TicketConflictError,
    NotFoundError as TicketNotFoundError,
)
from show2go.modules.ticket.domain.exceptions import TicketAlreadyUsedError, TicketWrongEventError

logger = structlog.get_logger(__name__)


@get("/health", tags=["health"], exclude_from_auth=True)
async def health() -> dict:
    return {"status": "ok", "service": "show2go"}


async def _sweep_expired_orders_loop(app: Litestar) -> None:
    """Фон: каждые 60с освобождает слоты/ShowCash протухших платёжных заказов."""
    from show2go.modules.ticket.application.use_cases.ticket import SweepExpiredOrdersUseCase

    container = app.state.dishka_container
    while True:
        await asyncio.sleep(60)
        try:
            async with container() as request_container:
                use_case = await request_container.get(SweepExpiredOrdersUseCase)
                await use_case.execute()
        except Exception as exc:  # noqa: BLE001 — фон не должен умирать
            logger.error("sweep_expired_orders_error", error=str(exc))


async def _retry_stuck_deposits_loop(app: Litestar) -> None:
    """Фон: каждые 5 мин добивает deposit по заказам в held (без него нет чека)."""
    from show2go.modules.ticket.application.use_cases.ticket import RetryStuckDepositsUseCase

    container = app.state.dishka_container
    while True:
        await asyncio.sleep(300)
        try:
            async with container() as request_container:
                use_case = await request_container.get(RetryStuckDepositsUseCase)
                await use_case.execute()
        except Exception as exc:  # noqa: BLE001 — фон не должен умирать
            logger.error("retry_stuck_deposits_error", error=str(exc))


async def _credit_due_cashback_loop(app: Litestar) -> None:
    """Фон: раз в час начисляет отложенный кэшбэк по заказам старше N дней от события."""
    from show2go.modules.ticket.application.use_cases.ticket import CreditDueCashbackUseCase

    container = app.state.dishka_container
    while True:
        await asyncio.sleep(3600)
        try:
            async with container() as request_container:
                use_case = await request_container.get(CreditDueCashbackUseCase)
                await use_case.execute()
        except Exception as exc:  # noqa: BLE001 — фон не должен умирать
            logger.error("credit_due_cashback_error", error=str(exc))


@asynccontextmanager
async def lifespan(app: Litestar) -> AsyncIterator[None]:
    """Кладёт в app.state синглтоны, которые читают контроллеры напрямую.

    auth-контроллеры читают app.state.jwt_service, event — app.state.media_root
    (перенесено из lifespan бывших сервисов).
    """
    container = app.state.dishka_container
    app.state.jwt_service = await container.get(JWTService)
    app.state.media_root = (await container.get(Settings)).media_root
    sweep_task = asyncio.create_task(_sweep_expired_orders_loop(app))
    stuck_task = asyncio.create_task(_retry_stuck_deposits_loop(app))
    cashback_task = asyncio.create_task(_credit_due_cashback_loop(app))
    try:
        yield
    finally:
        sweep_task.cancel()
        stuck_task.cancel()
        cashback_task.cancel()


def _bad_request(_: Request, exc: Exception) -> Response:
    return Response(content={"detail": str(exc)}, status_code=HTTP_400_BAD_REQUEST)


def _not_found(_: Request, exc: Exception) -> Response:
    return Response(content={"detail": str(exc)}, status_code=HTTP_404_NOT_FOUND)


def _conflict(_: Request, exc: Exception) -> Response:
    return Response(content={"detail": str(exc)}, status_code=HTTP_409_CONFLICT)


def _too_many_requests(_: Request, exc: Exception) -> Response:
    return Response(content={"detail": str(exc)}, status_code=HTTP_429_TOO_MANY_REQUESTS)


def _merge_exception_handlers() -> dict:
    """Объединяет обработчики всех модулей.

    Исключения у каждого модуля свои (одноимённые классы — разные типы),
    поэтому конфликтов при merge нет.
    """
    handlers: dict = {}
    for build in (auth_eh, account_eh, event_eh, finance_eh):
        handlers.update(build())
    # ticket/admin держат обработчики инлайн (у модулей нет своего error_handling)
    handlers.update(
        {
            TicketNotFoundError: _not_found,
            TicketConflictError: _conflict,
            TicketAlreadyUsedError: _conflict,
            TicketWrongEventError: _conflict,
            AdminNotFoundError: _not_found,
            AdminConflictError: _conflict,
            AdminValidationError: _bad_request,
            RateLimitError: _too_many_requests,
        }
    )
    return handlers


def create_app() -> Litestar:
    settings = Settings()
    setup_logging(settings.log_level)

    container = make_async_container(*collect_providers(), LitestarProvider())

    cors_config = CORSConfig(
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    openapi_config = OpenAPIConfig(
        title="Show2Go API",
        version="0.1.0",
        description="Модульный монолит show2go.",
        path="/schema",
    )

    app = Litestar(
        route_handlers=[
            health,
            # auth / account / event / finance
            auth_routers.api_v1_router,
            account_routers.api_v1_router,
            event_routers.api_v1_router,
            finance_routers.api_v1_router,
            # ticket / admin: единый router
            ticket_routers.router,
            admin_routers.router,
        ],
        lifespan=[lifespan],
        middleware=[CorrelationIdMiddleware, AuthMiddleware],
        cors_config=cors_config,
        plugins=[PydanticPlugin()],
        openapi_config=openapi_config,
        exception_handlers=_merge_exception_handlers(),
    )

    setup_dishka(container, app)
    return app
