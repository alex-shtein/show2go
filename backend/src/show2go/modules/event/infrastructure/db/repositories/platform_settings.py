"""Репозиторий глобальных настроек платформы."""

from dataclasses import dataclass
from typing import final

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from show2go.modules.event.infrastructure.db.models.platform_settings import PlatformSettingsModel


@final
@dataclass(slots=True, kw_only=True)
class PostgresPlatformSettingsRepository:
    _session: AsyncSession

    async def get(self) -> int:
        result = await self._session.execute(
            select(PlatformSettingsModel).where(PlatformSettingsModel.id == 1)
        )
        model = result.scalar_one_or_none()
        return model.cashback_percent if model else 0

    async def set(self, percent: int) -> None:
        # Upsert singleton-строки: на свежей БД строки id=1 ещё нет,
        # поэтому простой UPDATE не сработал бы (0 строк).
        stmt = pg_insert(PlatformSettingsModel).values(id=1, cashback_percent=percent)
        stmt = stmt.on_conflict_do_update(
            index_elements=[PlatformSettingsModel.id],
            set_={"cashback_percent": percent},
        )
        await self._session.execute(stmt)

    async def get_commission(self) -> int:
        result = await self._session.execute(
            select(PlatformSettingsModel).where(PlatformSettingsModel.id == 1)
        )
        model = result.scalar_one_or_none()
        return model.commission_percent if model else 7

    async def set_commission(self, percent: int) -> None:
        stmt = pg_insert(PlatformSettingsModel).values(id=1, commission_percent=percent)
        stmt = stmt.on_conflict_do_update(
            index_elements=[PlatformSettingsModel.id],
            set_={"commission_percent": percent},
        )
        await self._session.execute(stmt)
