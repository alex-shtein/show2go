"""Use cases возврата билетов (этап А2).

Флоу: пользователь создаёт заявку (RequestRefund) → админ подтверждает
(ConfirmRefund — сага, зеркальная покупке) или отклоняет (RejectRefund).

Сага подтверждения (зеркало `_issue_ticket`):
  1. refund.do в банк на рублёвую часть (для showcash-only заказа банка нет);
  2. вернуть ShowCash-часть на баланс;
  3. аннулировать начисленный кэшбэк (снять с баланса, не уходя в минус);
  4. освободить слот тарифа;
  5. транзакция REFUND (rub credit);
  6. пометить билет возвращённым, заказ — refunded, заявку — confirmed.
Всё в одной транзакции с FOR UPDATE на заявке/заказе; вызов банка — внутри
(как get_payment_status/deposit в finalize).
"""

import uuid
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from decimal import Decimal
from typing import final
from uuid import UUID

import structlog

from show2go.modules.auth.application.interfaces.email import EmailServiceProtocol
from show2go.modules.finance.application.interfaces.payment import PaymentGatewayProtocol
from show2go.modules.ticket.application.dtos.refund_request import RefundPaymentInfoDTO, RefundRequestDTO
from show2go.modules.ticket.application.exceptions import ConflictError, NotFoundError
from show2go.modules.ticket.application.interfaces.uow import UnitOfWorkProtocol
from show2go.modules.ticket.domain.entities.refund_request import RefundRequestEntity
from show2go.modules.ticket.infrastructure.adapters.account_adapter import TicketAccountAdapter
from show2go.modules.ticket.infrastructure.adapters.event_adapter import TicketEventAdapter
from show2go.modules.ticket.infrastructure.adapters.finance_adapter import TicketFinanceAdapter

logger = structlog.get_logger(__name__)


async def _notify(send, *, to: str | None, **kwargs) -> None:
    """Письмо-уведомление о решении по возврату; сбой отправки не роняет операцию."""
    if not to:
        return
    try:
        await send(to=to, **kwargs)
    except Exception as exc:
        logger.warning("refund_email_failed", error=str(exc))


def _to_dto(entity: RefundRequestEntity) -> RefundRequestDTO:
    return RefundRequestDTO(
        id=entity.id,
        ticket_id=entity.ticket_id,
        account_id=entity.account_id,
        amount_rub=entity.amount_rub,
        reason=entity.reason,
        status=entity.status,
        admin_comment=entity.admin_comment,
        event_title=entity.event_title,
        buyer_email=entity.buyer_email,
        resolved_at=entity.resolved_at,
        created_at=entity.created_at,
    )


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class RequestRefundUseCase:
    """Пользователь запрашивает возврат своего билета."""

    _uow: UnitOfWorkProtocol
    _event_service: TicketEventAdapter
    _finance_service: TicketFinanceAdapter

    async def execute(self, ticket_id: UUID, account_id: UUID, reason: str) -> RefundRequestDTO:
        reason = (reason or "").strip()
        if not reason:
            raise ConflictError("Укажите причину возврата")
        async with self._uow as uow:
            ticket = await uow.tickets.get_by_id(ticket_id)
            if ticket is None or ticket.account_id != account_id:
                raise NotFoundError("Билет не найден")
            if ticket.is_used:
                raise ConflictError("Использованный билет вернуть нельзя")
            if ticket.is_refunded:
                raise ConflictError("Билет уже возвращён")
            existing = await uow.refund_requests.get_active_by_ticket(ticket_id)
            if existing is not None:
                raise ConflictError("Заявка на возврат этого билета уже подана")

            # Возврат — только до начала мероприятия (после starts_at заявки не принимаются)
            events = await self._event_service.get_events_by_ids([ticket.event_id])
            event = events[0] if events else None
            if event is not None and event.starts_at <= datetime.now(UTC):
                raise ConflictError("Мероприятие уже началось — возврат недоступен")

            order = await self._finance_service.get_order_by_ticket(ticket_id)
            amount_rub = order.amount_rub if order else Decimal(0)
            event_title = order.event_title if order else (event.title if event else None)

            request = RefundRequestEntity(
                id=uuid.uuid4(),
                ticket_id=ticket_id,
                account_id=account_id,
                amount_rub=amount_rub,
                reason=reason,
                event_title=event_title,
                buyer_email=ticket.buyer_email,
            )
            await uow.refund_requests.save(request)
            await uow.commit()
        logger.info("refund_requested", request_id=str(request.id), ticket_id=str(ticket_id))
        return _to_dto(request)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetMyRefundRequestsUseCase:
    _uow: UnitOfWorkProtocol

    async def execute(self, account_id: UUID) -> list[RefundRequestDTO]:
        async with self._uow as uow:
            requests = await uow.refund_requests.get_by_account(account_id)
            return [_to_dto(r) for r in requests]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ListRefundRequestsUseCase:
    """Список заявок для админки: каждая обогащается расшифровкой платежа
    (externalId для поиска в ЛК банка, ₽/ShowCash, покупатель, тариф, дата)."""

    _uow: UnitOfWorkProtocol
    _finance_service: TicketFinanceAdapter

    async def execute(self, status: str = "new", limit: int = 20, offset: int = 0) -> list[RefundRequestDTO]:
        async with self._uow as uow:
            requests = await uow.refund_requests.get_by_status(status, limit=limit, offset=offset)
            result = []
            for r in requests:
                ticket = await uow.tickets.get_by_id(r.ticket_id)
                order = await self._finance_service.get_order_by_ticket(r.ticket_id)
                payment = RefundPaymentInfoDTO(
                    order_id=order.id if order else None,
                    bank_order_id=order.bank_order_id if order else None,
                    amount_rub=order.amount_rub if order else Decimal(0),
                    showcash_applied=order.showcash_applied if order
                        else Decimal(str(ticket.price_paid)) if ticket else Decimal(0),
                    buyer_name=f"{ticket.buyer_first_name} {ticket.buyer_last_name}" if ticket else None,
                    tier_name=ticket.tier_name if ticket else None,
                    paid_at=ticket.created_at if ticket else None,
                )
                result.append(replace(_to_dto(r), payment=payment))
            return result


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class RejectRefundUseCase:
    _uow: UnitOfWorkProtocol
    _email_service: EmailServiceProtocol

    async def execute(self, request_id: UUID, admin_comment: str | None = None) -> RefundRequestDTO:
        async with self._uow as uow:
            request = await uow.refund_requests.get_by_id_for_update(request_id)
            if request is None:
                raise NotFoundError("Заявка на возврат не найдена")
            if request.status != "new":
                raise ConflictError("Заявка уже рассмотрена")
            rejected = request.reject(admin_comment)
            await uow.refund_requests.update(rejected)
            await uow.commit()
        logger.info("refund_rejected", request_id=str(request_id))
        await _notify(
            self._email_service.send_refund_rejected_email,
            to=rejected.buyer_email,
            event_title=rejected.event_title,
            comment=admin_comment,
        )
        return _to_dto(rejected)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ConfirmRefundUseCase:
    """Админ подтверждает возврат — сага компенсаций (зеркало покупки)."""

    _uow: UnitOfWorkProtocol
    _account_service: TicketAccountAdapter
    _event_service: TicketEventAdapter
    _finance_service: TicketFinanceAdapter
    _payment_gateway: PaymentGatewayProtocol
    _email_service: EmailServiceProtocol

    async def execute(self, request_id: UUID) -> RefundRequestDTO:
        async with self._uow as uow:
            request = await uow.refund_requests.get_by_id_for_update(request_id)
            if request is None:
                raise NotFoundError("Заявка на возврат не найдена")
            if request.status != "new":
                raise ConflictError("Заявка уже рассмотрена")

            ticket = await uow.tickets.get_by_id(request.ticket_id)
            if ticket is None:
                raise NotFoundError("Билет не найден")
            if ticket.is_used:
                raise ConflictError("Использованный билет вернуть нельзя")
            if ticket.is_refunded:
                raise ConflictError("Билет уже возвращён")

            order = await self._finance_service.get_order_by_ticket_for_update(request.ticket_id)
            if order is not None and order.status != "completed":
                raise ConflictError("Оплата ещё не завершена — возврат недоступен")

            # 1. Банк: возврат рублёвой части (для showcash-only заказа банка нет).
            if order is not None and order.bank_order_id is not None and order.amount_rub > 0:
                await self._payment_gateway.refund(order.bank_order_id, order.amount_rub)
                await self._finance_service.update_order(order.refund())

            # 2. Вернуть ShowCash-часть на баланс.
            showcash_back = order.showcash_applied if order is not None else Decimal(str(ticket.price_paid))
            if showcash_back > 0:
                await self._account_service.credit_showcash(ticket.account_id, showcash_back)

            # 3. Кэшбэк отложенный: если ещё не начислен (cashback_credited_at is None) —
            #    просто не начисляем (заказ уходит в refunded, джоб его не возьмёт).
            #    Если уже начислен — аннулируем (не уходя в минус).
            if order is not None and order.cashback_credited_at is not None:
                cashback = order.cashback_amount()
                if cashback > 0:
                    balance = await self._account_service.get_showcash_balance(ticket.account_id)
                    clawback = min(cashback, balance)
                    if clawback > 0:
                        await self._account_service.deduct_showcash(ticket.account_id, clawback)

            # 4. Освободить слот тарифа.
            if ticket.tier_id is not None:
                await self._event_service.release_slot(ticket.tier_id)

            # 5. Транзакция REFUND (rub credit).
            if order is not None and order.amount_rub > 0:
                await self._finance_service.create_transaction(
                    account_id=ticket.account_id,
                    amount=float(order.amount_rub),
                    currency="rub",
                    direction="credit",
                    reference_id=ticket.id,
                    description=f"Возврат билета: {order.event_title} ({ticket.tier_name})",
                    tx_type="refund",
                )

            # 6. Пометить билет и заявку.
            await uow.tickets.update(ticket.mark_refunded())
            confirmed = request.confirm()
            await uow.refund_requests.update(confirmed)
            await uow.commit()

        logger.info("refund_confirmed", request_id=str(request_id), ticket_id=str(request.ticket_id))
        await _notify(
            self._email_service.send_refund_confirmed_email,
            to=confirmed.buyer_email,
            event_title=confirmed.event_title,
            amount_rub=str(confirmed.amount_rub),
        )
        return _to_dto(confirmed)
