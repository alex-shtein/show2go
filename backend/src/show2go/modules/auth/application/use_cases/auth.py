"""Use cases аутентификации: регистрация, вход, JWT, сброс пароля."""

from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import TYPE_CHECKING, final
from uuid import UUID, uuid4

import structlog
from passlib.context import CryptContext

from show2go.modules.auth.application.dtos.auth import CredentialDTO, LoginDTO, RegisterDTO
from show2go.modules.auth.application.exceptions import (
    AccountAlreadyExistsError,
    AccountBannedError,
    AccountNotFoundError,
    EmailTokenInvalidError,
    InvalidCredentialsError,
    UsernameTakenError,
)
from show2go.config.ratelimit import RateLimiterProtocol
from show2go.modules.auth.application.interfaces.email import EmailServiceProtocol
from show2go.modules.auth.application.interfaces.uow import UoWProtocol
from show2go.modules.auth.application.interfaces.account_service import AccountServiceProtocol
from show2go.modules.auth.application.mappers import CredentialMapper
from show2go.modules.auth.domain.entities.credential import CredentialEntity
from show2go.modules.auth.domain.value_objects.consent import Consent

if TYPE_CHECKING:
    from show2go.modules.auth.infrastructure.auth.jwt_service import JWTService

logger = structlog.get_logger(__name__)

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class RegisterUseCase:
    """Сохраняет pending-регистрацию в Redis и отправляет код верификации на email."""

    _uow: UoWProtocol
    _token_service: "JWTService"
    _email_service: EmailServiceProtocol
    _account_service: AccountServiceProtocol
    _rate: RateLimiterProtocol

    async def execute(self, dto: RegisterDTO) -> None:
        """Проверяет уникальность email и username, генерирует код и шлёт письмо."""
        await self._rate.hit(f"auth:register:{dto.email}", limit=5, window_seconds=300)
        async with self._uow as uow:
            already_exists = await uow.credentials.get_by_email(dto.email) is not None

        if already_exists:
            await self._email_service.send_already_registered_email(dto.email)
            logger.info("registration_attempt_existing_email", email=dto.email)
            return

        if await self._account_service.is_username_taken(dto.username):
            raise UsernameTakenError(f"Имя пользователя {dto.username!r} уже занято")

        hashed_password = _pwd_context.hash(dto.password)
        # Согласие фиксируется в момент подачи заявки (валидация RegisterRequest
        # гарантирует, что оба документа приняты).
        consent = Consent.current(consented_at=datetime.now(UTC))
        code = await self._token_service.save_pending_registration(
            email=dto.email,
            data={
                "email": dto.email,
                "hashed_password": hashed_password,
                "username": dto.username,
                "first_name": dto.first_name,
                "last_name": dto.last_name,
                "gender": dto.gender,
                "birth_date": dto.birth_date,
                "consented_at": consent.consented_at.isoformat(),
                "terms_version": consent.terms_version,
                "privacy_version": consent.privacy_version,
            },
        )
        await self._email_service.send_verification_email(dto.email, code)
        logger.info("registration_pending", email=dto.email)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class VerifyEmailCodeUseCase:
    """Проверяет код верификации, создаёт credential в БД, вызывает account-service."""

    _uow: UoWProtocol
    _token_service: "JWTService"
    _account_service: AccountServiceProtocol

    async def execute(self, email: str, code: str) -> CredentialDTO:
        """Валидирует код, создаёт CredentialEntity, удаляет pending из Redis."""
        pending = await self._token_service.get_pending_registration(email)
        if pending is None:
            raise EmailTokenInvalidError("Код верификации недействителен или истёк")
        if pending.get("code") != code:
            raise EmailTokenInvalidError("Неверный код верификации")

        consent = None
        if pending.get("consented_at"):
            consent = Consent(
                consented_at=datetime.fromisoformat(pending["consented_at"]),
                terms_version=pending.get("terms_version", ""),
                privacy_version=pending.get("privacy_version", ""),
            )

        async with self._uow as uow:
            if await uow.credentials.get_by_email(email) is not None:
                raise AccountAlreadyExistsError(f"Аккаунт {email!r} уже существует")

            credential = CredentialEntity(
                id=uuid4(),
                email=pending["email"],
                hashed_password=pending["hashed_password"],
                created_at=datetime.now(UTC),
                consent=consent,
            )
            await uow.credentials.save(credential)
            await uow.commit()

        await self._token_service.delete_pending_registration(email)

        await self._account_service.create_account(
            account_id=credential.id,
            email=pending["email"],
            username=pending["username"],
            first_name=pending["first_name"],
            last_name=pending["last_name"],
            gender=pending["gender"],
            birth_date=pending.get("birth_date"),
        )

        logger.info("email_verified", credential_id=str(credential.id), email=email)
        return CredentialMapper.to_dto(credential)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ResendVerificationCodeUseCase:
    """Повторно отправляет код верификации на email."""

    _token_service: "JWTService"
    _email_service: EmailServiceProtocol

    async def execute(self, email: str) -> None:
        """Обновляет код в Redis и повторно отправляет письмо."""
        pending = await self._token_service.get_pending_registration(email)
        if pending is None:
            raise EmailTokenInvalidError("Регистрация не найдена или истекла — начните заново")
        code = await self._token_service.refresh_pending_registration_code(email)
        await self._email_service.send_verification_email(email, code)
        logger.info("verification_code_resent", email=email)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class LoginUseCase:
    """Проверяет учётные данные и возвращает CredentialDTO при успехе."""

    _uow: UoWProtocol
    _rate: RateLimiterProtocol

    async def execute(self, dto: LoginDTO) -> CredentialDTO:
        """Ищет credential по email, проверяет пароль и статус."""
        await self._rate.hit(f"auth:login:{dto.email}", limit=10, window_seconds=60)
        async with self._uow as uow:
            credential = await uow.credentials.get_by_email(dto.email)
            if credential is None or not _pwd_context.verify(dto.password, credential.hashed_password):
                raise InvalidCredentialsError("Неверный email или пароль")
            if not credential.is_active or credential.is_banned:
                raise AccountBannedError("Аккаунт заблокирован")
            logger.info("logged_in", credential_id=str(credential.id))
            return CredentialMapper.to_dto(credential)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ForgotPasswordUseCase:
    """Отправляет письмо со ссылкой сброса пароля."""

    _uow: UoWProtocol
    _token_service: "JWTService"
    _email_service: EmailServiceProtocol

    async def execute(self, email: str) -> None:
        """Ищет credential по email и отправляет токен сброса пароля."""
        async with self._uow as uow:
            credential = await uow.credentials.get_by_email(email)
        if credential is None:
            logger.info("forgot_password_unknown_email", email=email)
            return
        token = await self._token_service.create_password_reset_token(credential.id)
        await self._email_service.send_password_reset_email(credential.email, token)
        logger.info("password_reset_email_sent", credential_id=str(credential.id))


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ResetPasswordUseCase:
    """Сбрасывает пароль по токену из письма."""

    _uow: UoWProtocol
    _token_service: "JWTService"

    async def execute(self, token: str, new_password: str) -> None:
        """Проверяет токен, обновляет хеш пароля и инвалидирует токен."""
        credential_id = await self._token_service.get_account_id_by_reset_token(token)
        if credential_id is None:
            raise EmailTokenInvalidError("Токен сброса пароля недействителен или истёк")
        async with self._uow as uow:
            credential = await uow.credentials.get_by_id(credential_id)
            if credential is None:
                raise AccountNotFoundError(f"Аккаунт {credential_id} не найден")
            updated = replace(credential, hashed_password=_pwd_context.hash(new_password))
            await uow.credentials.update(updated)
            await uow.commit()
        await self._token_service.invalidate_password_reset_token(token)
        logger.info("password_reset_completed", credential_id=str(credential_id))


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class SetBannedUseCase:
    """Устанавливает флаг is_banned для учётных данных (вызывается admin-service)."""

    _uow: UoWProtocol

    async def execute(self, credential_id: UUID, is_banned: bool) -> None:
        """Обновляет is_banned в БД."""
        async with self._uow as uow:
            credential = await uow.credentials.get_by_id(credential_id)
            if credential is None:
                raise AccountNotFoundError(f"Аккаунт {credential_id} не найден")
            updated = replace(credential, is_banned=is_banned)
            await uow.credentials.update(updated)
            await uow.commit()
        logger.info("credential_banned_updated", credential_id=str(credential_id), is_banned=is_banned)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class SetRoleUseCase:
    """Устанавливает роль пользователя (вызывается только суперадмином через admin-service)."""

    _uow: UoWProtocol

    async def execute(self, credential_id: UUID, role: str) -> None:
        """Обновляет role в БД. Допустимые значения: user, admin, superadmin."""
        if role not in ("user", "admin", "superadmin"):
            raise ValueError(f"Недопустимая роль: {role!r}")
        async with self._uow as uow:
            credential = await uow.credentials.get_by_id(credential_id)
            if credential is None:
                raise AccountNotFoundError(f"Аккаунт {credential_id} не найден")
            updated = replace(credential, role=role)
            await uow.credentials.update(updated)
            await uow.commit()
        logger.info("credential_role_updated", credential_id=str(credential_id), role=role)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class SetOrganizerUseCase:
    """Устанавливает флаг is_organizer (вызывается account-service при активации)."""

    _uow: UoWProtocol

    async def execute(self, credential_id: UUID, is_organizer: bool) -> None:
        """Обновляет is_organizer в БД."""
        async with self._uow as uow:
            credential = await uow.credentials.get_by_id(credential_id)
            if credential is None:
                raise AccountNotFoundError(f"Аккаунт {credential_id} не найден")
            updated = replace(credential, is_organizer=is_organizer)
            await uow.credentials.update(updated)
            await uow.commit()
        logger.info("credential_organizer_updated", credential_id=str(credential_id), is_organizer=is_organizer)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetAllCredentialsUseCase:
    """Возвращает все учётные данные (для admin-service)."""

    _uow: UoWProtocol

    async def execute(self) -> list:
        async with self._uow as uow:
            return await uow.credentials.get_all()
