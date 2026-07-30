"""Репозиторий заявок на возврат билета."""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from show2go.modules.ticket.domain.entities.refund_request import RefundRequestEntity
from show2go.modules.ticket.infrastructure.db.mappers.refund_request import RefundRequestMapper
from show2go.modules.ticket.infrastructure.db.models.refund_request import RefundRequestModel
from show2go.modules.ticket.infrastructure.db.models.ticket import TicketModel


class RefundRequestRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def count_pending_by_event(self, event_id: UUID) -> int:
        """Сколько нерассмотренных (new) заявок на возврат по событию.

        Пока есть хоть одна — событие не готово к выплате (сначала все возвраты)."""
        result = await self._session.execute(
            select(func.count())
            .select_from(RefundRequestModel)
            .join(TicketModel, TicketModel.id == RefundRequestModel.ticket_id)
            .where(TicketModel.event_id == event_id, RefundRequestModel.status == "new")
        )
        return int(result.scalar_one())

    async def get_by_id(self, request_id: UUID) -> RefundRequestEntity | None:
        model = await self._session.get(RefundRequestModel, request_id)
        return RefundRequestMapper.to_entity(model) if model else None

    async def get_by_id_for_update(self, request_id: UUID) -> RefundRequestEntity | None:
        """Блокирующее чтение — против гонки двух модераторов на одной заявке."""
        result = await self._session.execute(
            select(RefundRequestModel).where(RefundRequestModel.id == request_id).with_for_update()
        )
        model = result.scalar_one_or_none()
        return RefundRequestMapper.to_entity(model) if model else None

    async def get_active_by_ticket(self, ticket_id: UUID) -> RefundRequestEntity | None:
        """Активная (new/confirmed) заявка по билету — чтобы не плодить дубли."""
        result = await self._session.execute(
            select(RefundRequestModel).where(
                RefundRequestModel.ticket_id == ticket_id,
                RefundRequestModel.status.in_(("new", "confirmed")),
            )
        )
        model = result.scalars().first()
        return RefundRequestMapper.to_entity(model) if model else None

    async def get_by_status(self, status: str, limit: int = 20, offset: int = 0) -> list[RefundRequestEntity]:
        result = await self._session.execute(
            select(RefundRequestModel)
            .where(RefundRequestModel.status == status)
            .order_by(RefundRequestModel.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return [RefundRequestMapper.to_entity(m) for m in result.scalars().all()]

    async def get_by_account(self, account_id: UUID) -> list[RefundRequestEntity]:
        result = await self._session.execute(
            select(RefundRequestModel)
            .where(RefundRequestModel.account_id == account_id)
            .order_by(RefundRequestModel.created_at.desc())
        )
        return [RefundRequestMapper.to_entity(m) for m in result.scalars().all()]

    async def save(self, request: RefundRequestEntity) -> None:
        self._session.add(RefundRequestMapper.to_model(request))

    async def update(self, request: RefundRequestEntity) -> None:
        await self._session.merge(RefundRequestMapper.to_model(request))
