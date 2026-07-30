"""Обработчики исключений finance-service."""

from litestar import Request, Response
from litestar.status_codes import (
    HTTP_400_BAD_REQUEST,
    HTTP_502_BAD_GATEWAY,
)

from show2go.modules.finance.domain.exceptions import DomainValidationError
from show2go.modules.finance.infrastructure.exceptions import PaymentGatewayError


def setup_exception_handlers() -> dict:
    def _json(request: Request, exc: Exception, status: int) -> Response:
        return Response({"detail": str(exc)}, status_code=status)

    return {
        DomainValidationError: lambda r, e: _json(r, e, HTTP_400_BAD_REQUEST),
        PaymentGatewayError: lambda r, e: _json(r, e, HTTP_502_BAD_GATEWAY),
    }
