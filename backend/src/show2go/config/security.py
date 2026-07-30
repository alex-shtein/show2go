"""Аутентификация и middleware на уровне приложения (заменяет api-gateway).

JWT проверяется в процессе через auth.JWTService, identity кладётся в
request.state (account_id / is_organizer / role) — контроллеры всех модулей
читают именно это. Таблица публичных маршрутов перенесена из gateway.
Здесь же — guard'ы админки и CorrelationIdMiddleware.
"""

from uuid import UUID, uuid4

import structlog
from litestar import Request
from litestar.connection import ASGIConnection
from litestar.enums import ScopeType
from litestar.exceptions import PermissionDeniedException
from litestar.handlers.base import BaseRouteHandler
from litestar.middleware import AbstractMiddleware
from litestar.types import ASGIApp, Receive, Scope, Send

from show2go.modules.auth.infrastructure.auth.jwt_service import JWTService

logger = structlog.get_logger(__name__)

# ── Роли админки ──
ADMIN_ROLES = frozenset({"admin", "superadmin"})


def admin_guard(connection: ASGIConnection, _: BaseRouteHandler) -> None:
    """Guard админ-маршрутов: role ∈ {admin, superadmin}, иначе 403."""
    if connection.scope.get("state", {}).get("role") not in ADMIN_ROLES:
        raise PermissionDeniedException("Доступ запрещён")


def superadmin_guard(connection: ASGIConnection, _: BaseRouteHandler) -> None:
    """Guard управления ролями: только superadmin (403 даже обычному admin)."""
    if connection.scope.get("state", {}).get("role") != "superadmin":
        raise PermissionDeniedException("Требуются права суперадминистратора")


# ── Публичные маршруты (порт из api-gateway/routing/routes.py) ──
_PUBLIC_ROUTES: frozenset[tuple[str, str]] = frozenset(
    {
        ("POST", "/api/v1/auth/register"),
        ("POST", "/api/v1/auth/login"),
        ("POST", "/api/v1/auth/refresh"),
        ("POST", "/api/v1/auth/verify-code"),
        ("POST", "/api/v1/auth/resend-code"),
        ("POST", "/api/v1/auth/forgot-password"),
        ("POST", "/api/v1/auth/reset-password"),
    }
)

_PUBLIC_PREFIXES: tuple[str, ...] = (
    "/api/v1/events",
    "/api/v1/settings",
    "/api/v1/organizers/",
)

# Служебные пути, не требующие JWT.
_EXEMPT_SUBSTRINGS: tuple[str, ...] = ("/schema", "/health", "/media")


def is_public(method: str, path: str) -> bool:
    """Маршрут доступен без JWT."""
    if (method.upper(), path) in _PUBLIC_ROUTES:
        return True
    if method.upper() == "GET" and any(path.startswith(p) for p in _PUBLIC_PREFIXES):
        return True
    # Делегатские эндпоинты сканера — публичные (token в пути).
    if path.startswith("/api/v1/scanner/") and not path.startswith("/api/v1/scanner/events/"):
        return True
    # Callback эквайринга Альфа-Банка (статус перепроверяется запросом к банку).
    if path.startswith("/api/v1/webhooks/alfabank"):
        return True
    return False


class AuthMiddleware(AbstractMiddleware):
    """Проверяет JWT в процессе и кладёт identity в request.state."""

    scopes = {ScopeType.HTTP}

    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app=app)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        request: Request = Request(scope)
        path: str = scope["path"]
        method: str = request.method

        if any(sub in path for sub in _EXEMPT_SUBSTRINGS):
            await self.app(scope, receive, send)
            return

        token = self._bearer(request)
        if token:
            payload = await self._decode(request, token)
            if payload is not None:
                state = scope.setdefault("state", {})
                state["account_id"] = UUID(payload["sub"])
                state["is_organizer"] = bool(payload.get("is_organizer", False))
                state["role"] = payload.get("role", "user")

        if not is_public(method, path) and "account_id" not in scope.get("state", {}):
            await self._unauthorized(send)
            return

        await self.app(scope, receive, send)

    @staticmethod
    def _bearer(request: Request) -> str | None:
        header = request.headers.get("Authorization", "")
        return header[7:] if header.startswith("Bearer ") else None

    async def _decode(self, request: Request, token: str) -> dict | None:
        container = request.app.state.dishka_container
        jwt_service: JWTService = await container.get(JWTService)
        payload = jwt_service.decode_token(token)
        if payload is None or payload.get("type") != "access":
            return None
        if await jwt_service.is_token_blacklisted(token):
            return None
        return payload

    @staticmethod
    async def _unauthorized(send: Send) -> None:
        import json

        body = json.dumps({"detail": "Требуется авторизация"}, ensure_ascii=False).encode()
        await send(
            {
                "type": "http.response.start",
                "status": 401,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(body)).encode()),
                ],
            }
        )
        await send({"type": "http.response.body", "body": body})


class CorrelationIdMiddleware:
    """Читает X-Request-ID из заголовка и биндит в structlog contextvars."""

    def __init__(self, app: ASGIApp) -> None:
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return

        headers = {
            k.decode().lower(): v.decode()
            for k, v in scope.get("headers", [])
        }
        request_id = headers.get("x-request-id") or str(uuid4())
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=request_id)

        await self._app(scope, receive, send)
