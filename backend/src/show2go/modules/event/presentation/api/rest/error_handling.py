"""Обработчики ошибок event-service."""

import traceback

import structlog
from litestar import Request, Response
from litestar.exceptions import HTTPException, ValidationException
from litestar.status_codes import (
    HTTP_400_BAD_REQUEST,
    HTTP_403_FORBIDDEN,
    HTTP_404_NOT_FOUND,
    HTTP_409_CONFLICT,
    HTTP_422_UNPROCESSABLE_ENTITY,
    HTTP_500_INTERNAL_SERVER_ERROR,
)

from show2go.modules.event.application.exceptions import ConflictError, NotFoundError
from show2go.modules.event.application.use_cases.event import AccessDeniedError, ValidationError
from show2go.modules.event.domain.entities.event import DomainEventError
from show2go.modules.event.domain.exceptions import DomainValidationError

logger = structlog.get_logger(__name__)


def setup_exception_handlers() -> dict:
    def _err(status: int, msg: str) -> Response:
        return Response(content={"detail": msg}, status_code=status)

    def _http_exc(req: Request, exc: HTTPException) -> Response:
        content: dict = {"detail": exc.detail}
        if getattr(exc, "extra", None):
            content["extra"] = exc.extra
        return Response(content=content, status_code=exc.status_code)

    def _unhandled(req: Request, exc: Exception) -> Response:
        logger.error(
            "unhandled_exception",
            path=req.url.path,
            method=req.method,
            exc_type=type(exc).__name__,
            traceback=traceback.format_exc(),
        )
        return _err(HTTP_500_INTERNAL_SERVER_ERROR, "Internal Server Error")

    return {
        HTTPException: _http_exc,
        NotFoundError: lambda _req, exc: _err(HTTP_404_NOT_FOUND, str(exc)),
        ConflictError: lambda _req, exc: _err(HTTP_409_CONFLICT, str(exc)),
        AccessDeniedError: lambda _req, exc: _err(HTTP_403_FORBIDDEN, str(exc)),
        ValidationError: lambda _req, exc: _err(HTTP_422_UNPROCESSABLE_ENTITY, str(exc)),
        DomainValidationError: lambda _req, exc: _err(HTTP_400_BAD_REQUEST, str(exc)),
        DomainEventError: lambda _req, exc: _err(HTTP_409_CONFLICT, str(exc)),
        Exception: _unhandled,
    }
