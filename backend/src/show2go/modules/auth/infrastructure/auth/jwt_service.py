"""Сервис JWT-токенов: создание, валидация, хранение в Redis."""

import json
import random
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, final
from uuid import UUID

import jwt
import redis.asyncio as aioredis
import structlog

logger = structlog.get_logger(__name__)


@final
@dataclass(slots=True, kw_only=True)
class JWTService:
    """Создаёт и проверяет JWT-токены, хранит refresh-токены и pending-регистрации в Redis."""

    _redis: aioredis.Redis
    _secret: str
    _access_expire: timedelta
    _refresh_expire: timedelta
    _pending_registration_ttl: int
    _password_reset_ttl: int
    _algorithm: str = "HS256"

    @classmethod
    def from_settings(cls, redis: aioredis.Redis, settings: Any) -> "JWTService":
        """Создаёт JWTService из настроек приложения."""
        return cls(
            _redis=redis,
            _secret=settings.jwt_secret_key,
            _access_expire=timedelta(minutes=settings.jwt_access_token_expire_minutes),
            _refresh_expire=timedelta(days=settings.jwt_refresh_token_expire_days),
            _pending_registration_ttl=settings.email_verify_ttl_seconds,
            _password_reset_ttl=settings.password_reset_ttl_seconds,
        )

    def create_access_token(self, account_id: UUID, is_organizer: bool = False, role: str = "user") -> str:
        """Создаёт access-токен с account_id, флагом is_organizer и ролью."""
        now = datetime.now(UTC)
        payload = {
            "sub": str(account_id),
            "is_organizer": is_organizer,
            "role": role,
            "type": "access",
            "exp": now + self._access_expire,
            "iat": now,
        }
        return jwt.encode(payload, self._secret, algorithm=self._algorithm)

    def create_refresh_token(self, account_id: UUID, is_organizer: bool = False, role: str = "user") -> str:
        """Создаёт refresh-токен с account_id, флагом is_organizer и ролью."""
        now = datetime.now(UTC)
        payload = {
            "sub": str(account_id),
            "is_organizer": is_organizer,
            "role": role,
            "type": "refresh",
            "exp": now + self._refresh_expire,
            "iat": now,
        }
        return jwt.encode(payload, self._secret, algorithm=self._algorithm)

    def decode_token(self, token: str) -> dict | None:
        """Декодирует токен — возвращает payload или None при невалидном токене."""
        try:
            return jwt.decode(token, self._secret, algorithms=[self._algorithm])
        except jwt.ExpiredSignatureError:
            logger.debug("token_expired")
            return None
        except jwt.InvalidTokenError:
            logger.warning("token_invalid")
            return None

    async def store_refresh_token(self, account_id: UUID, token: str) -> None:
        """Сохраняет refresh-токен в Redis."""
        await self._redis.set(
            f"refresh_token:{account_id}",
            token,
            ex=int(self._refresh_expire.total_seconds()),
        )

    async def get_refresh_token(self, account_id: UUID) -> str | None:
        """Возвращает сохранённый refresh-токен аккаунта."""
        return await self._redis.get(f"refresh_token:{account_id}")

    async def revoke_refresh_token(self, account_id: UUID) -> None:
        """Удаляет refresh-токен аккаунта из Redis."""
        await self._redis.delete(f"refresh_token:{account_id}")
        logger.debug("refresh_token_revoked", account_id=str(account_id))

    async def blacklist_access_token(self, token: str, expires_in: int) -> None:
        """Добавляет access-токен в блэклист на время его жизни."""
        await self._redis.set(f"blacklist:{token}", "1", ex=expires_in)
        logger.debug("access_token_blacklisted", expires_in=expires_in)

    async def is_token_blacklisted(self, token: str) -> bool:
        """Возвращает True если токен находится в блэклисте."""
        return await self._redis.exists(f"blacklist:{token}") > 0

    async def save_pending_registration(
        self, email: str, data: dict[str, Any]
    ) -> str:
        """Генерирует 6-значный код, добавляет в data и сохраняет в Redis с TTL. Возвращает код."""
        code = f"{random.randint(0, 999999):06d}"
        payload = {**data, "code": code}
        await self._redis.set(
            f"pending_registration:{email}",
            json.dumps(payload),
            ex=self._pending_registration_ttl,
        )
        logger.debug("pending_registration_saved", email=email)
        return code

    async def get_pending_registration(self, email: str) -> dict[str, Any] | None:
        """Возвращает данные pending-регистрации по email или None если отсутствует."""
        value = await self._redis.get(f"pending_registration:{email}")
        if value is None:
            return None
        return json.loads(value)

    async def delete_pending_registration(self, email: str) -> None:
        """Удаляет pending-регистрацию из Redis."""
        await self._redis.delete(f"pending_registration:{email}")
        logger.debug("pending_registration_deleted", email=email)

    async def refresh_pending_registration_code(self, email: str) -> str:
        """Генерирует новый 6-значный код и обновляет pending-регистрацию в Redis. Возвращает код."""
        value = await self._redis.get(f"pending_registration:{email}")
        if value is None:
            return ""
        data = json.loads(value)
        code = f"{random.randint(0, 999999):06d}"
        data["code"] = code
        await self._redis.set(
            f"pending_registration:{email}",
            json.dumps(data),
            ex=self._pending_registration_ttl,
        )
        return code

    async def create_password_reset_token(self, account_id: UUID) -> str:
        """Генерирует токен сброса пароля и сохраняет его в Redis с TTL."""
        token = secrets.token_urlsafe(32)
        await self._redis.set(f"password_reset:{token}", str(account_id), ex=self._password_reset_ttl)
        logger.debug("password_reset_token_created", account_id=str(account_id))
        return token

    async def get_account_id_by_reset_token(self, token: str) -> UUID | None:
        """Возвращает account_id по токену сброса пароля или None если токен недействителен."""
        value = await self._redis.get(f"password_reset:{token}")
        if value is None:
            return None
        return UUID(value)

    async def invalidate_password_reset_token(self, token: str) -> None:
        """Удаляет токен сброса пароля из Redis."""
        await self._redis.delete(f"password_reset:{token}")
        logger.debug("password_reset_token_invalidated")

    async def mark_needs_refresh(self, account_id: UUID, ttl: int = 7200) -> None:
        """Помечает токен аккаунта как устаревший — следующий verify вернёт 401."""
        await self._redis.set(f"needs_refresh:{account_id}", "1", ex=ttl)
        logger.debug("needs_refresh_marked", account_id=str(account_id))

    async def check_and_clear_needs_refresh(self, account_id: UUID) -> bool:
        """Проверяет флаг needs_refresh и атомарно удаляет его. Возвращает True если был установлен."""
        key = f"needs_refresh:{account_id}"
        value = await self._redis.getdel(key)
        return value is not None
