"""Единые настройки модульного монолита show2go.

Сливает переменные всех бывших сервисов в один класс. Имена полей совпадают с
переменными окружения (pydantic-settings матчит регистронезависимо), поэтому
явные alias не нужны.
"""

from pathlib import Path
from typing import Literal, final

from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


@final
class Settings(BaseSettings):
    """Конфигурация всего backend из переменных окружения."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    # ── App ──
    debug: bool = False
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    # ── JWT (auth) ──
    jwt_secret_key: str = "change-me"
    jwt_access_token_expire_minutes: int = 30
    jwt_refresh_token_expire_days: int = 30

    # ── PostgreSQL (один на всё) ──
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "show2go"
    postgres_user: str = "show2go"
    postgres_password: str = "show2go"

    # ── Redis (один на всё) ──
    redis_url: str = "redis://localhost:6379/0"
    redis_cache_ttl: int = 3600

    # ── Media ──
    media_root: Path = Path("/app/media")
    media_base_url: str = "/media"

    # ── SMTP (auth, admin) ──
    smtp_host: str = "localhost"
    smtp_port: int = 465
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_sender_email: str = "noreply@show2go.ru"
    smtp_sender_name: str = "Show2Go"
    base_url: str = "https://show2go.ru"
    email_verify_ttl_hours: int = 24
    password_reset_ttl_minutes: int = 60

    # ── Платежи (finance) ──
    payment_gateway: str = "stub"  # stub | alfabank
    alfabank_username: str = ""
    alfabank_password: str = ""
    alfabank_base_url: str = "https://alfa.rbsuat.com/payment/rest"
    alfabank_verify_ssl: bool = False  # у тестового стенда самоподписанный сертификат
    alfabank_ca_bundle: str = ""  # доп. корни поверх certifi (Минцифры); в образе — /app/certs/russian_trusted_ca.pem
    payment_return_url: str = "https://show2go.ru/payment/result"
    payment_order_ttl_minutes: int = 20  # протухание неоплаченного заказа
    stub_base_url: str = "http://localhost"
    webhook_secret: str = "secret"

    # ── CORS ──
    cors_origins: list[str] = ["https://show2go.ru", "http://localhost:5173"]

    # ── Производные ──
    @computed_field
    def sqlalchemy_database_uri(self) -> str:
        """URL для SQLAlchemy async engine (asyncpg)."""
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def database_url(self) -> str:
        """Алиас sqlalchemy_database_uri (event/ticket/admin использовали это имя)."""
        return self.sqlalchemy_database_uri

    @property
    def email_verify_ttl_seconds(self) -> int:
        return self.email_verify_ttl_hours * 3600

    @property
    def password_reset_ttl_seconds(self) -> int:
        return self.password_reset_ttl_minutes * 60
