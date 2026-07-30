"""Контроллер аутентификации."""

from datetime import UTC, datetime
from uuid import UUID

import structlog
from dishka.integrations.litestar import FromDishka, inject
from litestar import Controller, Request, post
from litestar.exceptions import NotAuthorizedException
from litestar.status_codes import HTTP_200_OK, HTTP_201_CREATED, HTTP_202_ACCEPTED, HTTP_204_NO_CONTENT

from show2go.modules.auth.application.dtos.auth import LoginDTO, RegisterDTO
from show2go.modules.auth.application.interfaces.repositories import CredentialRepositoryProtocol
from show2go.modules.auth.application.use_cases.auth import (
    ForgotPasswordUseCase,
    LoginUseCase,
    RegisterUseCase,
    ResendVerificationCodeUseCase,
    ResetPasswordUseCase,
    VerifyEmailCodeUseCase,
)
from show2go.modules.auth.infrastructure.auth.jwt_service import JWTService
from show2go.modules.auth.presentation.api.rest.v1.schemas.requests.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    ResendVerificationCodeRequest,
    ResetPasswordRequest,
    VerifyEmailCodeRequest,
)
from show2go.modules.auth.presentation.api.rest.v1.schemas.responses.auth import TokenResponse

logger = structlog.get_logger(__name__)


class AuthController(Controller):
    """Регистрация, вход, выход и обновление токенов."""

    path = "/auth"
    tags = ["Auth"]

    @post("/register", status_code=HTTP_202_ACCEPTED)
    @inject
    async def register(
        self,
        data: RegisterRequest,
        use_case: FromDishka[RegisterUseCase],
    ) -> None:
        """Инициирует регистрацию — сохраняет pending и отправляет код на email."""
        dto = RegisterDTO(
            email=data.email,
            password=data.password,
            username=data.username,
            first_name=data.first_name,
            last_name=data.last_name,
            gender=data.gender,
            birth_date=data.birth_date.isoformat() if data.birth_date else None,
        )
        await use_case.execute(dto)

    @post("/verify-code", status_code=HTTP_201_CREATED)
    @inject
    async def verify_code(
        self,
        data: VerifyEmailCodeRequest,
        use_case: FromDishka[VerifyEmailCodeUseCase],
    ) -> None:
        """Проверяет код из письма и создаёт аккаунт в БД."""
        await use_case.execute(email=str(data.email), code=data.code)

    @post("/resend-code", status_code=HTTP_204_NO_CONTENT)
    @inject
    async def resend_code(
        self,
        data: ResendVerificationCodeRequest,
        use_case: FromDishka[ResendVerificationCodeUseCase],
    ) -> None:
        """Повторно отправляет код верификации на email."""
        await use_case.execute(email=str(data.email))

    @post("/login", status_code=HTTP_200_OK)
    @inject
    async def login(
        self,
        request: Request,
        data: LoginRequest,
        use_case: FromDishka[LoginUseCase],
    ) -> TokenResponse:
        """Аутентифицирует аккаунт и возвращает токены."""
        dto = LoginDTO(email=str(data.email), password=data.password)
        credential = await use_case.execute(dto)

        jwt_service: JWTService = request.app.state.jwt_service
        access_token = jwt_service.create_access_token(
            account_id=credential.id, is_organizer=credential.is_organizer, role=credential.role
        )
        refresh_token = jwt_service.create_refresh_token(
            account_id=credential.id, is_organizer=credential.is_organizer, role=credential.role
        )
        await jwt_service.store_refresh_token(credential.id, refresh_token)
        await jwt_service.check_and_clear_needs_refresh(credential.id)

        return TokenResponse(access_token=access_token, refresh_token=refresh_token)

    @post("/logout", status_code=HTTP_204_NO_CONTENT)
    async def logout(self, request: Request) -> None:
        """Инвалидирует текущий access-токен и удаляет refresh-токен."""
        authorization = request.headers.get("Authorization", "")
        if not authorization.startswith("Bearer "):
            return

        token = authorization.removeprefix("Bearer ")
        jwt_service: JWTService = request.app.state.jwt_service
        payload = jwt_service.decode_token(token)
        if payload:
            exp = payload.get("exp", 0)
            remaining = max(0, int(exp - datetime.now(UTC).timestamp()))
            await jwt_service.blacklist_access_token(token, remaining)

            sub = payload.get("sub")
            if sub:
                await jwt_service.revoke_refresh_token(UUID(sub))

    @post("/refresh", status_code=HTTP_200_OK)
    @inject
    async def refresh(
        self,
        request: Request,
        data: RefreshRequest,
        credential_repo: FromDishka[CredentialRepositoryProtocol],
    ) -> TokenResponse:
        """Выпускает новые токены по валидному refresh-токену (ротация)."""
        jwt_service: JWTService = request.app.state.jwt_service
        payload = jwt_service.decode_token(data.refresh_token)
        if not payload or payload.get("type") != "refresh":
            raise NotAuthorizedException("Невалидный refresh-токен")

        account_id = UUID(payload["sub"])
        stored = await jwt_service.get_refresh_token(account_id)
        if stored != data.refresh_token:
            raise NotAuthorizedException("Refresh-токен отозван или не совпадает")

        credential = await credential_repo.get_by_id(account_id)
        is_organizer = credential.is_organizer if credential else payload.get("is_organizer", False)
        role = credential.role if credential else payload.get("role", "user")

        new_access = jwt_service.create_access_token(account_id=account_id, is_organizer=is_organizer, role=role)
        new_refresh = jwt_service.create_refresh_token(account_id=account_id, is_organizer=is_organizer, role=role)
        await jwt_service.store_refresh_token(account_id, new_refresh)

        return TokenResponse(access_token=new_access, refresh_token=new_refresh)

    @post("/forgot-password", status_code=HTTP_204_NO_CONTENT)
    @inject
    async def forgot_password(
        self,
        data: ForgotPasswordRequest,
        use_case: FromDishka[ForgotPasswordUseCase],
    ) -> None:
        """Отправляет письмо со ссылкой сброса пароля."""
        await use_case.execute(str(data.email))

    @post("/reset-password", status_code=HTTP_204_NO_CONTENT)
    @inject
    async def reset_password(
        self,
        data: ResetPasswordRequest,
        use_case: FromDishka[ResetPasswordUseCase],
    ) -> None:
        """Устанавливает новый пароль по токену из письма."""
        await use_case.execute(data.token, data.new_password)
