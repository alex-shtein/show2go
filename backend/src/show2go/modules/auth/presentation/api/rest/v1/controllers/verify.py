"""Контроллер верификации JWT (используется api-gateway)."""

from uuid import UUID

import structlog
from dishka.integrations.litestar import FromDishka, inject
from litestar import Controller, Request, post
from litestar.exceptions import NotAuthorizedException
from litestar.status_codes import HTTP_200_OK

from show2go.modules.auth.application.interfaces.repositories import CredentialRepositoryProtocol
from show2go.modules.auth.infrastructure.auth.jwt_service import JWTService
from show2go.modules.auth.presentation.api.rest.v1.schemas.responses.auth import VerifyResponse

logger = structlog.get_logger(__name__)


class VerifyController(Controller):
    """Проверяет Bearer-токен для api-gateway."""

    path = "/auth"
    tags = ["Auth"]

    @post("/verify", status_code=HTTP_200_OK)
    @inject
    async def verify(
        self,
        request: Request,
        credential_repo: FromDishka[CredentialRepositoryProtocol],
    ) -> VerifyResponse:
        """Проверяет access-токен и возвращает {account_id, is_organizer, role} или 401.

        is_organizer и role читаются из БД, чтобы изменения (одобрение заявки организатора,
        смена роли) вступали в силу немедленно без перелогина.
        """
        authorization = request.headers.get("Authorization", "")
        if not authorization.startswith("Bearer "):
            raise NotAuthorizedException("Отсутствует Bearer-токен")

        token = authorization.removeprefix("Bearer ")
        jwt_service: JWTService = request.app.state.jwt_service

        if await jwt_service.is_token_blacklisted(token):
            raise NotAuthorizedException("Токен отозван")

        payload = jwt_service.decode_token(token)
        if payload is None or payload.get("type") != "access":
            raise NotAuthorizedException("Невалидный или истёкший токен")

        account_id = UUID(payload["sub"])
        credential = await credential_repo.get_by_id(account_id)
        if credential is None or credential.is_banned:
            raise NotAuthorizedException("Аккаунт не найден или заблокирован")

        if await jwt_service.check_and_clear_needs_refresh(account_id):
            raise NotAuthorizedException("token_outdated")

        return VerifyResponse(
            account_id=account_id,
            is_organizer=credential.is_organizer,
            role=credential.role,
        )
