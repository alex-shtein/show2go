"""Репозиторий билетов."""

from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from show2go.modules.ticket.domain.entities.ticket import TicketEntity
from show2go.modules.ticket.infrastructure.db.mappers.ticket import TicketMapper
from show2go.modules.ticket.infrastructure.db.models.ticket import TicketModel


class TicketRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_event_sales_summary(self, event_id: UUID) -> list[dict]:
        """Продажи по событию, сгруппированные по тарифу и цене (для отчёта агента).

        price_paid = полная цена билета (₽ + ShowCash), поэтому подходит как база
        для комиссии. Возвращённые билеты считаются отдельно, в выручку не идут.
        """
        result = await self._session.execute(
            select(
                TicketModel.tier_id,
                TicketModel.tier_name,
                TicketModel.price_paid,
                func.count().filter(~TicketModel.is_refunded).label("sold"),
                func.count().filter(TicketModel.is_refunded).label("refunded"),
            )
            .where(TicketModel.event_id == event_id)
            .group_by(TicketModel.tier_id, TicketModel.tier_name, TicketModel.price_paid)
            .order_by(TicketModel.price_paid.desc())
        )
        return [
            {
                "tier_id": row.tier_id,
                "tier_name": row.tier_name,
                "price": Decimal(str(row.price_paid)),
                "sold": row.sold,
                "refunded": row.refunded,
            }
            for row in result.all()
        ]

    async def get_event_ids_with_sales(self) -> list[UUID]:
        """ID событий, по которым есть хоть один билет — кандидаты на выплату."""
        result = await self._session.execute(
            select(TicketModel.event_id).distinct()
        )
        return list(result.scalars().all())

    async def get_by_id(self, ticket_id: UUID) -> TicketEntity | None:
        result = await self._session.execute(
            select(TicketModel).where(TicketModel.id == ticket_id)
        )
        model = result.scalar_one_or_none()
        return TicketMapper.to_entity(model) if model else None

    async def get_by_qr_token(self, qr_token: str) -> TicketEntity | None:
        result = await self._session.execute(
            select(TicketModel).where(TicketModel.qr_token == qr_token)
        )
        model = result.scalar_one_or_none()
        return TicketMapper.to_entity(model) if model else None

    async def get_by_account(
        self,
        account_id: UUID,
        limit: int = 20,
        offset: int = 0,
    ) -> list[TicketEntity]:
        result = await self._session.execute(
            select(TicketModel)
            .where(TicketModel.account_id == account_id)
            .order_by(TicketModel.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return [TicketMapper.to_entity(m) for m in result.scalars().all()]

    async def get_by_event(self, event_id: UUID) -> list[TicketEntity]:
        result = await self._session.execute(
            select(TicketModel)
            .where(TicketModel.event_id == event_id)
            .order_by(TicketModel.created_at.desc())
        )
        return [TicketMapper.to_entity(m) for m in result.scalars().all()]

    async def has_active_ticket_for_event(self, account_id: UUID, event_id: UUID) -> bool:
        """Есть ли у аккаунта невозвращённый билет на событие (для лимита бесплатных)."""
        result = await self._session.execute(
            select(TicketModel.id)
            .where(
                TicketModel.account_id == account_id,
                TicketModel.event_id == event_id,
                TicketModel.is_refunded.is_(False),
            )
            .limit(1)
        )
        return result.first() is not None

    async def save(self, ticket: TicketEntity) -> None:
        self._session.add(TicketMapper.to_model(ticket))

    async def update(self, ticket: TicketEntity) -> None:
        await self._session.merge(TicketMapper.to_model(ticket))
