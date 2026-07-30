"""Обработчики исключений для REST API auth-service."""

import structlog
from litestar import Request, Response
from litestar.status_codes import (
    HTTP_400_BAD_REQUEST,
    HTTP_401_UNAUTHORIZED,
    HTTP_403_FORBIDDEN,
    HTTP_404_NOT_FOUND,
    HTTP_409_CONFLICT,
    HTTP_500_INTERNAL_SERVER_ERROR,
    HTTP_502_BAD_GATEWAY,
)

from show2go.modules.auth.application.exceptions import (
    AccountAlreadyExistsError,
    AccountBannedError,
    AccountNotFoundError,
    EmailTokenInvalidError,
    InvalidCredentialsError,
    UsernameTakenError,
)
from show2go.modules.auth.domain.exceptions import DomainValidationError
from show2go.modules.auth.infrastructure.exceptions import (
    AccountServiceError,
    EmailDeliveryError,
    RepositoryError,
)

logger = structlog.get_logger(__name__)


def setup_exception_handlers() -> dict[type[Exception], callable]:
    """Создаёт обработчики исключений."""
    return {
        AccountNotFoundError: _not_found,
        AccountAlreadyExistsError: _conflict,
        UsernameTakenError: _conflict,
        InvalidCredentialsError: _unauthorized,
        AccountBannedError: _forbidden,
        EmailTokenInvalidError: _bad_request,
        DomainValidationError: _bad_request,
        RepositoryError: _internal,
        EmailDeliveryError: _bad_gateway,
        AccountServiceError: _bad_gateway,
    }


def _not_found(_: Request, exc: Exception) -> Response:
    logger.warning("not_found", error=str(exc))
    return Response(content={"message": str(exc)}, status_code=HTTP_404_NOT_FOUND)


def _conflict(_: Request, exc: Exception) -> Response:
    logger.warning("conflict", error=str(exc))
    return Response(content={"message": str(exc)}, status_code=HTTP_409_CONFLICT)


def _unauthorized(_: Request, exc: Exception) -> Response:
    logger.warning("unauthorized", error=str(exc))
    return Response(content={"message": str(exc)}, status_code=HTTP_401_UNAUTHORIZED)


def _forbidden(_: Request, exc: Exception) -> Response:
    logger.warning("forbidden", error=str(exc))
    return Response(content={"message": str(exc)}, status_code=HTTP_403_FORBIDDEN)


def _bad_request(_: Request, exc: Exception) -> Response:
    logger.warning("bad_request", error=str(exc))
    return Response(content={"message": str(exc)}, status_code=HTTP_400_BAD_REQUEST)


def _internal(_: Request, exc: Exception) -> Response:
    logger.error("internal_error", error=str(exc))
    return Response(content={"message": "Внутренняя ошибка сервера."}, status_code=HTTP_500_INTERNAL_SERVER_ERROR)


def _bad_gateway(_: Request, exc: Exception) -> Response:
    logger.error("bad_gateway", error=str(exc))
    return Response(content={"message": "Внешний сервис недоступен."}, status_code=HTTP_502_BAD_GATEWAY)
