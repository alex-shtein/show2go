"""Dishka-провайдеры модуля auth.

Settings, engine, sessionmaker и request-session — центральные (show2go.config).
Redis модуль создаёт сам внутри get_jwt_service (нужен decode_responses=True),
поэтому тип Redis наружу не публикуется — нет коллизии с центральным Redis.
"""

import httpx
import redis.asyncio as aioredis
import structlog
from dishka import Provider, Scope, provide
from sqlalchemy.ext.asyncio import AsyncSession

from show2go.modules.auth.application.interfaces.account_service import AccountServiceProtocol
from show2go.modules.auth.application.interfaces.email import EmailServiceProtocol
from show2go.modules.auth.application.interfaces.repositories import CredentialRepositoryProtocol
from show2go.modules.auth.application.interfaces.uow import UoWProtocol
from show2go.modules.auth.application.use_cases.auth import (
    ForgotPasswordUseCase,
    LoginUseCase,
    RegisterUseCase,
    ResendVerificationCodeUseCase,
    ResetPasswordUseCase,
    GetAllCredentialsUseCase,
    SetBannedUseCase,
    SetOrganizerUseCase,
    SetRoleUseCase,
    VerifyEmailCodeUseCase,
)
from show2go.config.settings import Settings
from show2go.modules.auth.infrastructure.auth.jwt_service import JWTService
from show2go.modules.auth.infrastructure.db.repositories.credential import PostgresCredentialRepository
from show2go.modules.auth.infrastructure.db.uow import PostgresUoW
from show2go.modules.auth.infrastructure.adapters.account_adapter import AuthAccountAdapter
from show2go.modules.account.application.interfaces.uow import UoWProtocol as AccountUoW
from show2go.modules.account.application.use_cases.profile import CreateProfileUseCase
from show2go.config.ratelimit import RateLimiterProtocol
from show2go.modules.auth.infrastructure.email.smtp import SmtpEmailService

logger = structlog.get_logger(__name__)


class RepositoryProvider(Provider):
    """UoW и репозитории поверх центральной request-сессии."""

    @provide(scope=Scope.REQUEST)
    def get_uow(self, session: AsyncSession) -> UoWProtocol:
        return PostgresUoW(_session=session)

    @provide(scope=Scope.REQUEST)
    def get_credential_repo(self, session: AsyncSession) -> CredentialRepositoryProtocol:
        return PostgresCredentialRepository(_session=session)


class InfrastructureProvider(Provider):
    """Синглтоны инфраструктуры модуля."""

    @provide(scope=Scope.APP)
    def get_jwt_service(self, settings: Settings) -> JWTService:
        # auth держит собственный Redis-клиент (decode_responses=True),
        # не пересекаясь с центральным bytes-клиентом.
        client = aioredis.from_url(str(settings.redis_url), decode_responses=True)
        return JWTService.from_settings(redis=client, settings=settings)

    @provide(scope=Scope.APP)
    def get_email_service(self, settings: Settings) -> EmailServiceProtocol:
        return SmtpEmailService(
            _host=settings.smtp_host,
            _port=settings.smtp_port,
            _username=settings.smtp_username,
            _password=settings.smtp_password,
            _sender_email=settings.smtp_sender_email,
            _sender_name=settings.smtp_sender_name,
            _base_url=settings.base_url,
        )

    @provide(scope=Scope.REQUEST)
    def get_account_service_client(
        self, create_profile: CreateProfileUseCase, account_uow: AccountUoW
    ) -> AccountServiceProtocol:
        return AuthAccountAdapter(create_profile, account_uow)


class UseCaseProvider(Provider):
    """Use cases — создаются на каждый запрос."""

    @provide(scope=Scope.REQUEST)
    def get_register(
        self,
        uow: UoWProtocol,
        token_service: JWTService,
        email_service: EmailServiceProtocol,
        account_service: AccountServiceProtocol,
        rate: RateLimiterProtocol,
    ) -> RegisterUseCase:
        return RegisterUseCase(
            _uow=uow,
            _token_service=token_service,
            _email_service=email_service,
            _account_service=account_service,
            _rate=rate,
        )

    @provide(scope=Scope.REQUEST)
    def get_verify_email(
        self,
        uow: UoWProtocol,
        token_service: JWTService,
        account_service: AccountServiceProtocol,
    ) -> VerifyEmailCodeUseCase:
        return VerifyEmailCodeUseCase(
            _uow=uow, _token_service=token_service, _account_service=account_service
        )

    @provide(scope=Scope.REQUEST)
    def get_resend_code(
        self, token_service: JWTService, email_service: EmailServiceProtocol
    ) -> ResendVerificationCodeUseCase:
        return ResendVerificationCodeUseCase(
            _token_service=token_service, _email_service=email_service
        )

    @provide(scope=Scope.REQUEST)
    def get_login(self, uow: UoWProtocol, rate: RateLimiterProtocol) -> LoginUseCase:
        return LoginUseCase(_uow=uow, _rate=rate)

    @provide(scope=Scope.REQUEST)
    def get_forgot_password(
        self,
        uow: UoWProtocol,
        token_service: JWTService,
        email_service: EmailServiceProtocol,
    ) -> ForgotPasswordUseCase:
        return ForgotPasswordUseCase(
            _uow=uow, _token_service=token_service, _email_service=email_service
        )

    @provide(scope=Scope.REQUEST)
    def get_reset_password(
        self, uow: UoWProtocol, token_service: JWTService
    ) -> ResetPasswordUseCase:
        return ResetPasswordUseCase(_uow=uow, _token_service=token_service)

    @provide(scope=Scope.REQUEST)
    def get_set_banned(self, uow: UoWProtocol) -> SetBannedUseCase:
        return SetBannedUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_set_organizer(self, uow: UoWProtocol) -> SetOrganizerUseCase:
        return SetOrganizerUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_set_role(self, uow: UoWProtocol) -> SetRoleUseCase:
        return SetRoleUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_all_credentials(self, uow: UoWProtocol) -> GetAllCredentialsUseCase:
        return GetAllCredentialsUseCase(_uow=uow)


def get_providers() -> list:
    """Провайдеры модуля auth (без Settings/DB/Redis — они центральные)."""
    return [RepositoryProvider(), InfrastructureProvider(), UseCaseProvider()]
