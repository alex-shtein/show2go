"""Репозиторий платёжных заказов — SQLAlchemy."""

from dataclasses import dataclass
from datetime import datetime
from typing import final
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from show2go.modules.finance.domain.entities.payment_order import PaymentOrderEntity
from show2go.modules.finance.infrastructure.db.mappers.payment_order import PaymentOrderMapper
from show2go.modules.finance.infrastructure.db.models.payment_order import PaymentOrderModel


@final
@dataclass(slots=True, kw_only=True)
class PostgresPaymentOrderRepository:
    _session: AsyncSession

    async def get_by_id(self, order_id: UUID) -> PaymentOrderEntity | None:
        model = await self._session.get(PaymentOrderModel, order_id)
        return PaymentOrderMapper.to_entity(model) if model else None

    async def get_by_id_for_update(self, order_id: UUID) -> PaymentOrderEntity | None:
        """Блокирующее чтение — против гонки callback vs poll на одном заказе."""
        result = await self._session.execute(
            select(PaymentOrderModel).where(PaymentOrderModel.id == order_id).with_for_update()
        )
        model = result.scalar_one_or_none()
        return PaymentOrderMapper.to_entity(model) if model else None

    async def get_by_ticket_id(self, ticket_id: UUID) -> PaymentOrderEntity | None:
        result = await self._session.execute(
            select(PaymentOrderModel).where(PaymentOrderModel.ticket_id == ticket_id)
        )
        model = result.scalar_one_or_none()
        return PaymentOrderMapper.to_entity(model) if model else None

    async def get_by_ticket_id_for_update(self, ticket_id: UUID) -> PaymentOrderEntity | None:
        """Заказ по выпущенному билету — для возврата (блокирующее чтение)."""
        result = await self._session.execute(
            select(PaymentOrderModel).where(PaymentOrderModel.ticket_id == ticket_id).with_for_update()
        )
        model = result.scalar_one_or_none()
        return PaymentOrderMapper.to_entity(model) if model else None

    async def get_expired_pending(self, now: datetime, limit: int = 50) -> list[PaymentOrderEntity]:
        result = await self._session.execute(
            select(PaymentOrderModel)
            .where(PaymentOrderModel.status == "pending", PaymentOrderModel.expires_at <= now)
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
        return [PaymentOrderMapper.to_entity(m) for m in result.scalars().all()]

    async def get_stale_held(self, older_than: datetime, limit: int = 50) -> list[PaymentOrderEntity]:
        """Заказы, застрявшие в held: билет выдан, deposit не прошёл → нет чека (54-ФЗ).

        Возраст считаем по created_at: held наступает через минуты после создания.
        """
        result = await self._session.execute(
            select(PaymentOrderModel)
            .where(PaymentOrderModel.status == "held", PaymentOrderModel.created_at <= older_than)
            .limit(limit)
        )
        return [PaymentOrderMapper.to_entity(m) for m in result.scalars().all()]

    async def get_due_cashback(self, starts_before: datetime, limit: int = 100) -> list[PaymentOrderEntity]:
        """Completed-заказы, которым пора начислить отложенный кэшбэк:
        кэшбэк ещё не начислен и с даты события прошло ≥ N дней (starts_before = now − N).
        """
        result = await self._session.execute(
            select(PaymentOrderModel)
            .where(
                PaymentOrderModel.status == "completed",
                PaymentOrderModel.cashback_credited_at.is_(None),
                PaymentOrderModel.event_starts_at.is_not(None),
                PaymentOrderModel.event_starts_at <= starts_before,
                PaymentOrderModel.amount_rub > 0,
            )
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
        return [PaymentOrderMapper.to_entity(m) for m in result.scalars().all()]

    async def save(self, order: PaymentOrderEntity) -> None:
        self._session.add(PaymentOrderMapper.to_model(order))

    async def update(self, order: PaymentOrderEntity) -> None:
        model = await self._session.get(PaymentOrderModel, order.id)
        if model is None:
            raise ValueError(f"Платёжный заказ {order.id} не найден")
        PaymentOrderMapper.update_model(model, order)
