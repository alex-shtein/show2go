"""SQLAlchemy-модель учётных данных (схема auth)."""

from datetime import UTC, datetime
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy import Boolean, DateTime, Index, String, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Базовый класс для моделей auth-service."""


class CredentialModel(Base):
    """Учётные данные пользователя — email, пароль, статусы."""

    __tablename__ = "credentials"
    __table_args__ = (
        Index("ix_auth_credentials_email", "email", unique=True),
        {"schema": "auth"},
    )

    def __init__(
        self,
        *,
        id: UUID,
        email: str,
        hashed_password: str,
        is_active: bool = True,
        is_banned: bool = False,
        is_organizer: bool = False,
        role: str = "user",
        created_at: datetime,
        consented_at: datetime | None = None,
        terms_version: str | None = None,
        privacy_version: str | None = None,
    ) -> None:
        """Инициализирует экземпляр CredentialModel."""
        self.id = id
        self.email = email
        self.hashed_password = hashed_password
        self.is_active = is_active
        self.is_banned = is_banned
        self.is_organizer = is_organizer
        self.role = role
        self.created_at = created_at
        self.consented_at = consented_at
        self.terms_version = terms_version
        self.privacy_version = privacy_version

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, nullable=False)
    # Уникальность обеспечивает именованный индекс ix_auth_credentials_email (см. __table_args__),
    # отдельный column-unique не нужен — иначе дублирующий constraint credentials_email_key.
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=sa.true()
    )
    is_banned: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=sa.false()
    )
    is_organizer: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=sa.false()
    )
    role: Mapped[str] = mapped_column(
        String(20), nullable=False, default="user", server_default="user"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )
    # Фиксация согласия на юридические документы при регистрации
    consented_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    terms_version: Mapped[str | None] = mapped_column(String(20), nullable=True)
    privacy_version: Mapped[str | None] = mapped_column(String(20), nullable=True)

    def __repr__(self) -> str:
        """Строковое представление CredentialModel."""
        return f"<CredentialModel(id={self.id!s}, email={self.email!r})>"
