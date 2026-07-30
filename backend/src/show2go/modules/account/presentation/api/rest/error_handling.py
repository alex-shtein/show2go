"""Обработчики исключений для account-service."""

from litestar import Request, Response
from litestar.status_codes import (
    HTTP_400_BAD_REQUEST,
    HTTP_402_PAYMENT_REQUIRED,
    HTTP_404_NOT_FOUND,
    HTTP_409_CONFLICT,
    HTTP_500_INTERNAL_SERVER_ERROR,
)

from show2go.modules.account.application.exceptions import (
    AccountAlreadyExistsError,
    AccountNotFoundError,
    InsufficientFundsError,
    NotFoundError,
    ValidationError,
)
from show2go.modules.account.domain.exceptions import DomainValidationError


def setup_exception_handlers() -> dict:
    """Возвращает словарь обработчиков исключений."""

    def _json(request: Request, exc: Exception, status: int) -> Response:
        return Response({"detail": str(exc)}, status_code=status)

    return {
        ValidationError: lambda r, e: _json(r, e, HTTP_400_BAD_REQUEST),
        DomainValidationError: lambda r, e: _json(r, e, HTTP_400_BAD_REQUEST),
        AccountNotFoundError: lambda r, e: _json(r, e, HTTP_404_NOT_FOUND),
        NotFoundError: lambda r, e: _json(r, e, HTTP_404_NOT_FOUND),
        AccountAlreadyExistsError: lambda r, e: _json(r, e, HTTP_409_CONFLICT),
        InsufficientFundsError: lambda r, e: _json(r, e, HTTP_402_PAYMENT_REQUIRED),
    }
