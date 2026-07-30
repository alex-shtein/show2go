"""Репозиторий отметок «выплачено» (тонкий CRUD, без доменного слоя)."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from show2go.modules.ticket.infrastructure.db.models.payout_mark import PayoutMarkModel


class PayoutMarkRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_paid_event_ids(self) -> set[UUID]:
        result = await self._session.execute(select(PayoutMarkModel.event_id))
        return set(result.scalars().all())

    async def is_paid(self, event_id: UUID) -> bool:
        return (await self._session.get(PayoutMarkModel, event_id)) is not None

    async def mark(self, event_id: UUID, account_id: UUID) -> None:
        """Идемпотентно: повторная отметка ничего не меняет."""
        if await self._session.get(PayoutMarkModel, event_id) is not None:
            return
        self._session.add(
            PayoutMarkModel(event_id=event_id, paid_at=datetime.now(UTC), paid_by=account_id)
        )

    async def unmark(self, event_id: UUID) -> None:
        await self._session.execute(
            delete(PayoutMarkModel).where(PayoutMarkModel.event_id == event_id)
        )
