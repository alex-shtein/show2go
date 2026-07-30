"""SQLAlchemy-модель глобальных настроек платформы."""

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from show2go.modules.event.infrastructure.db.models import mapper_registry


@mapper_registry.mapped
class PlatformSettingsModel:
    """Синглтон-строка с настройками платформы (id всегда = 1)."""

    __tablename__ = "platform_settings"
    __table_args__ = {"schema": "events"}

    id: Mapped[int] = mapped_column(sa.Integer, primary_key=True)
    cashback_percent: Mapped[int] = mapped_column(sa.Integer, nullable=False, default=0)
    # Комиссия площадки, % от полной цены билета (этап В). Дефолт 7.
    commission_percent: Mapped[int] = mapped_column(
        sa.Integer, nullable=False, default=7, server_default="7"
    )
