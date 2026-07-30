"""Use cases для билетов."""

import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import final
from uuid import UUID

import structlog

from show2go.modules.finance.application.interfaces.payment import FiscalReceiptDTO, PaymentGatewayProtocol
from show2go.modules.finance.domain.entities.payment_order import PaymentOrderEntity
from show2go.modules.ticket.application.dtos.event import SlotReservation
from show2go.modules.ticket.application.dtos.ticket import PurchaseResultDTO, PurchaseTicketDTO, TicketDTO
from show2go.modules.ticket.application.fiscal import build_receipt_item_name
from show2go.modules.ticket.application.interfaces.uow import UnitOfWorkProtocol
from show2go.modules.ticket.infrastructure.adapters.account_adapter import TicketAccountAdapter
from show2go.modules.ticket.infrastructure.adapters.event_adapter import TicketEventAdapter
from show2go.modules.ticket.infrastructure.adapters.finance_adapter import TicketFinanceAdapter
from show2go.modules.ticket.domain.entities.ticket import TicketEntity
from show2go.modules.finance.infrastructure.exceptions import PaymentGatewayError
from show2go.modules.ticket.application.exceptions import ConflictError, NotFoundError

logger = structlog.get_logger(__name__)


def _to_dto(entity: TicketEntity) -> TicketDTO:
    return TicketDTO(
        id=entity.id,
        event_id=entity.event_id,
        account_id=entity.account_id,
        qr_token=entity.qr_token,
        price_paid=entity.price_paid,
        currency=entity.currency,
        buyer_first_name=entity.buyer_first_name,
        buyer_last_name=entity.buyer_last_name,
        buyer_email=entity.buyer_email,
        buyer_username=entity.buyer_username,
        scanned_by=entity.scanned_by,
        is_used=entity.is_used,
        used_at=entity.used_at,
        is_refunded=entity.is_refunded,
        refunded_at=entity.refunded_at,
        created_at=entity.created_at,
        tier_id=entity.tier_id,
        tier_name=entity.tier_name,
    )


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class _PurchaseSagaMixinBase:
    """Общие шаги саги покупки: выпуск билета и компенсация заказа."""

    _uow: UnitOfWorkProtocol
    _account_service: TicketAccountAdapter
    _event_service: TicketEventAdapter
    _finance_service: TicketFinanceAdapter

    async def _issue_ticket(
        self,
        *,
        account_id: UUID,
        event_id: UUID,
        tier_id: UUID,
        tier_name: str,
        event_title: str,
        price: Decimal,
        rub_paid: Decimal,
        showcash_applied: Decimal,
    ) -> TicketEntity:
        """Создаёт билет + транзакции на общей сессии. Без commit.

        Кэшбэк здесь НЕ начисляется — он отложенный (через N дней после события),
        начисляется фоново по payment_order (CreditDueCashbackUseCase).
        """
        buyer = await self._account_service.get_buyer_info(account_id)
        ticket = TicketEntity(
            id=uuid.uuid4(),
            event_id=event_id,
            account_id=account_id,
            qr_token=secrets.token_urlsafe(32),
            price_paid=float(price),
            currency="rub",
            buyer_first_name=buyer.first_name,
            buyer_last_name=buyer.last_name,
            buyer_email=buyer.email,
            buyer_username=buyer.username,
            tier_id=tier_id,
            tier_name=tier_name,
        )
        await self._uow.tickets.save(ticket)
        # Транзакции только на положительные суммы (инвариант amount>0).
        if rub_paid > 0:
            await self._finance_service.create_transaction(
                account_id=account_id,
                amount=float(rub_paid),
                currency="rub",
                direction="debit",
                reference_id=ticket.id,
                description=f"Покупка билета: {event_title} ({tier_name})",
            )
        if showcash_applied > 0:
            await self._finance_service.create_transaction(
                account_id=account_id,
                amount=float(showcash_applied),
                currency="showcash",
                direction="debit",
                reference_id=ticket.id,
                description=f"Оплата ShowCash: {event_title} ({tier_name})",
            )
        return ticket

    async def _compensate(self, order: PaymentOrderEntity) -> None:
        """Возвращает слот тарифа и удержанный ShowCash. Без commit."""
        await self._event_service.release_slot(order.tier_id)
        if order.showcash_applied > 0:
            await self._account_service.credit_showcash(order.account_id, order.showcash_applied)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class PurchaseTicketUseCase:
    """Init покупки: резерв слота (+ ShowCash) и регистрация заказа в банке.

    rub_to_pay == 0 (всё покрыто ShowCash) — билет выпускается сразу, банк не
    участвует. Иначе: TX1 фиксирует резерв слота, удержание ShowCash и
    pending-заказ; затем внешний вызов банка (вне транзакции); TX2 сохраняет
    bank_order_id, при ошибке банка — компенсация. Заказ доводится до билета
    в FinalizePurchaseUseCase (webhook банка или poll с фронта).
    """

    _uow: UnitOfWorkProtocol
    _account_service: TicketAccountAdapter
    _event_service: TicketEventAdapter
    _finance_service: TicketFinanceAdapter
    _payment_gateway: PaymentGatewayProtocol
    _order_ttl_minutes: int

    async def _build_receipt(
        self, *, slot: SlotReservation, account_id: UUID, amount: Decimal
    ) -> FiscalReceiptDTO:
        """Корзина для фискализации. Уходит банку один раз — при регистрации заказа.

        Поставщик в чеке — организатор события (агентская схема): без его ИНН
        вся выручка станет доходом S2G. Событие без реквизитов организатора не
        должно доходить до продажи (гейт в модерации) — здесь страховка.
        """
        buyer = await self._account_service.get_buyer_info(account_id)
        organizer = (
            await self._account_service.get_organizer_payout_info(slot.organizer_id)
            if slot.organizer_id
            else None
        )
        if organizer is None or not organizer.inn or not organizer.legal_name:
            logger.error("fiscal_supplier_missing", organizer_id=str(slot.organizer_id))
            raise ConflictError("Продажа недоступна: у организатора не заполнены реквизиты")
        if not buyer.email:
            raise ConflictError("Для оплаты нужен подтверждённый email")
        return FiscalReceiptDTO(
            item_name=build_receipt_item_name(
                event_title=slot.title,
                starts_at=slot.starts_at,
                city=slot.city,
                venue_address=slot.venue_address,
                tier_name=slot.tier_name,
            ),
            amount=amount,
            customer_email=buyer.email,
            supplier_name=organizer.legal_name,
            supplier_inn=organizer.inn,
        )

    async def execute(self, dto: PurchaseTicketDTO) -> PurchaseResultDTO:
        saga = _PurchaseSagaMixinBase(
            _uow=self._uow,
            _account_service=self._account_service,
            _event_service=self._event_service,
            _finance_service=self._finance_service,
        )
        slot = await self._event_service.reserve_slot(dto.event_id, dto.tier_id)  # decrement тарифа, без commit
        price = Decimal(str(slot.tier_price))

        showcash_applied = Decimal(0)
        if dto.use_showcash:
            balance = await self._account_service.get_showcash_balance(dto.account_id)
            showcash_applied = min(balance, price)
            if showcash_applied > 0:
                await self._account_service.deduct_showcash(dto.account_id, showcash_applied)  # без commit

        rub_to_pay = price - showcash_applied

        if rub_to_pay == 0:
            # Полностью покрыто ShowCash (или билет бесплатный) — банк не нужен.
            async with self._uow as uow:
                # Бесплатное мероприятие (тариф 0 ₽) — один билет на аккаунт.
                # Проверка до commit: при отказе резерв слота откатится.
                if price == 0 and await uow.tickets.has_active_ticket_for_event(
                    dto.account_id, dto.event_id
                ):
                    raise ConflictError("На бесплатное мероприятие — один билет на аккаунт")
                ticket = await saga._issue_ticket(
                    account_id=dto.account_id,
                    event_id=dto.event_id,
                    tier_id=slot.tier_id,
                    tier_name=slot.tier_name,
                    event_title=slot.title,
                    price=price,
                    rub_paid=Decimal(0),
                    showcash_applied=showcash_applied,
                )
                await uow.commit()
            logger.info("ticket_purchased_showcash", ticket_id=ticket.id, event_id=dto.event_id)
            return PurchaseResultDTO(status="completed", ticket=_to_dto(ticket))

        # До TX1: если реквизитов для чека нет — падаем, пока резерв слота не закоммичен.
        receipt = await self._build_receipt(slot=slot, account_id=dto.account_id, amount=rub_to_pay)

        order = PaymentOrderEntity(
            id=uuid.uuid4(),
            account_id=dto.account_id,
            event_id=dto.event_id,
            tier_id=slot.tier_id,
            amount_rub=rub_to_pay,
            showcash_applied=showcash_applied,
            event_title=slot.title,
            tier_name=slot.tier_name,
            cashback_percent=Decimal(str(slot.cashback_percent)),
            event_starts_at=slot.starts_at,  # для отложенного кэшбэка
            expires_at=datetime.now(UTC) + timedelta(minutes=self._order_ttl_minutes),
        )
        async with self._uow as uow:
            await self._finance_service.save_order(order)
            await uow.commit()  # TX1: слот занят, ShowCash удержан, заказ pending

        try:
            init = await self._payment_gateway.create_payment(rub_to_pay, order.id, receipt)
        except Exception as exc:
            async with self._uow as uow:
                await saga._compensate(order)
                await self._finance_service.update_order(order.fail())
                await uow.commit()
            logger.error("payment_init_failed", order_id=str(order.id), error=str(exc))
            raise PaymentGatewayError("Не удалось создать платёж, попробуйте позже") from exc

        async with self._uow as uow:
            await self._finance_service.update_order(order.attach_bank_order(init.gateway_payment_id))
            await uow.commit()  # TX2: связка с банком

        logger.info("payment_order_created", order_id=str(order.id), bank_order_id=init.gateway_payment_id)
        return PurchaseResultDTO(status="pending", order_id=order.id, payment_url=init.payment_url)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class FinalizePurchaseUseCase:
    """Доводит платёжный заказ до результата. Идемпотентен, зовётся из webhook и poll.

    held у банка → выпуск билета (commit) → deposit (списание холда) → completed.
    Если deposit упал — заказ остаётся held (деньги захолдированы, билет выпущен),
    следующий вызов повторит deposit. Отказ банка → компенсация. Протухший
    pending → компенсация; если юзер успел оплатить протухший заказ — reverse.
    """

    _uow: UnitOfWorkProtocol
    _account_service: TicketAccountAdapter
    _event_service: TicketEventAdapter
    _finance_service: TicketFinanceAdapter
    _payment_gateway: PaymentGatewayProtocol

    async def execute(self, order_id: UUID) -> PurchaseResultDTO:
        saga = _PurchaseSagaMixinBase(
            _uow=self._uow,
            _account_service=self._account_service,
            _event_service=self._event_service,
            _finance_service=self._finance_service,
        )
        async with self._uow as uow:
            order = await self._finance_service.get_order_for_update(order_id)
            if order is None:
                raise NotFoundError("Платёжный заказ не найден")

            # Терминальные состояния — идемпотентный ответ
            if order.status in ("completed", "refunded"):
                ticket = await uow.tickets.get_by_id(order.ticket_id) if order.ticket_id else None
                return PurchaseResultDTO(status=order.status, ticket=_to_dto(ticket) if ticket else None, order_id=order.id)
            if order.status in ("failed", "expired"):
                await self._reverse_if_paid_late(order)
                return PurchaseResultDTO(status=order.status, order_id=order.id)

            if order.status == "held":
                # Билет уже выпущен, не прошёл только deposit — повторяем.
                await self._try_deposit(order)
                ticket = await uow.tickets.get_by_id(order.ticket_id) if order.ticket_id else None
                await uow.commit()
                return PurchaseResultDTO(status="completed", ticket=_to_dto(ticket) if ticket else None, order_id=order.id)

            # pending
            if order.bank_order_id is None:
                return PurchaseResultDTO(status="pending", order_id=order.id)

            status = await self._payment_gateway.get_payment_status(order.bank_order_id)

            if status.is_held or status.is_completed:
                ticket = await saga._issue_ticket(
                    account_id=order.account_id,
                    event_id=order.event_id,
                    tier_id=order.tier_id,
                    tier_name=order.tier_name,
                    event_title=order.event_title,
                    price=order.amount_rub + order.showcash_applied,
                    rub_paid=order.amount_rub,
                    showcash_applied=order.showcash_applied,
                )
                held = order.hold(ticket.id)
                await self._finance_service.update_order(held)
                await uow.commit()  # билет выпущен, деньги захолдированы
                # Списание холда — вне транзакции; при ошибке заказ остаётся held,
                # повторный finalize повторит deposit.
                if not status.is_completed:
                    await self._try_deposit(held)
                else:
                    async with self._uow as uow2:
                        await self._finance_service.update_order(held.complete())
                        await uow2.commit()
                logger.info("payment_finalized", order_id=str(order.id), ticket_id=str(ticket.id))
                return PurchaseResultDTO(status="completed", ticket=_to_dto(ticket), order_id=order.id)

            if status.is_failed:
                await saga._compensate(order)
                await self._finance_service.update_order(order.fail())
                await uow.commit()
                logger.info("payment_failed", order_id=str(order.id))
                return PurchaseResultDTO(status="failed", order_id=order.id)

            if order.is_expired(datetime.now(UTC)):
                await saga._compensate(order)
                await self._finance_service.update_order(order.expire())
                await uow.commit()
                logger.info("payment_order_expired", order_id=str(order.id))
                return PurchaseResultDTO(status="expired", order_id=order.id)

            return PurchaseResultDTO(status="pending", order_id=order.id)

    async def _try_deposit(self, order: PaymentOrderEntity) -> None:
        """Deposit холда; при успехе заказ → completed. Ошибки не роняют финализацию."""
        if order.bank_order_id is None:
            return
        try:
            status = await self._payment_gateway.get_payment_status(order.bank_order_id)
            if not status.is_completed:
                await self._payment_gateway.deposit(order.bank_order_id, order.amount_rub)
            async with self._uow as uow:
                await self._finance_service.update_order(order.complete())
                await uow.commit()
        except Exception as exc:
            logger.error("deposit_failed_will_retry", order_id=str(order.id), error=str(exc))

    async def _reverse_if_paid_late(self, order: PaymentOrderEntity) -> None:
        """Юзер оплатил уже протухший заказ — отменяем холд, чтобы деньги вернулись."""
        if order.status != "expired" or order.bank_order_id is None:
            return
        try:
            status = await self._payment_gateway.get_payment_status(order.bank_order_id)
            if status.is_held:
                await self._payment_gateway.reverse(order.bank_order_id)
                logger.info("late_payment_reversed", order_id=str(order.id))
        except Exception as exc:
            logger.error("late_reverse_failed", order_id=str(order.id), error=str(exc))


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class SweepExpiredOrdersUseCase:
    """Фоновая зачистка протухших pending-заказов: возврат слота и ShowCash."""

    _uow: UnitOfWorkProtocol
    _account_service: TicketAccountAdapter
    _event_service: TicketEventAdapter
    _finance_service: TicketFinanceAdapter
    _payment_gateway: PaymentGatewayProtocol

    async def execute(self) -> int:
        saga = _PurchaseSagaMixinBase(
            _uow=self._uow,
            _account_service=self._account_service,
            _event_service=self._event_service,
            _finance_service=self._finance_service,
        )
        now = datetime.now(UTC)
        swept = 0
        async with self._uow as uow:
            expired = await self._finance_service.get_expired_pending_orders(now)
            for order in expired:
                await saga._compensate(order)
                await self._finance_service.update_order(order.expire())
                swept += 1
            if swept:
                await uow.commit()
        if swept:
            logger.info("expired_orders_swept", count=swept)
        return swept


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class RetryStuckDepositsUseCase:
    """Добивает заказы, застрявшие в held: билет выдан, deposit не прошёл.

    Пока нет deposit — касса не пробила чек (54-ФЗ), а услуга уже оказана.
    Повтор идёт через FinalizePurchaseUseCase (идемпотентен). Что не добилось —
    остаётся в логе как `stuck_held_orders` для разбора вручную.
    """

    _finance_service: TicketFinanceAdapter
    _finalize: "FinalizePurchaseUseCase"
    _stale_after_minutes: int = 15

    async def execute(self) -> int:
        older_than = datetime.now(UTC) - timedelta(minutes=self._stale_after_minutes)
        stale = await self._finance_service.get_stale_held_orders(older_than)
        if not stale:
            return 0
        logger.warning(
            "stuck_held_orders",
            count=len(stale),
            order_ids=[str(o.id) for o in stale],
            stale_after_minutes=self._stale_after_minutes,
        )
        retried = 0
        for order in stale:
            try:
                await self._finalize.execute(order.id)
                retried += 1
            except Exception as exc:
                logger.error("stuck_held_retry_failed", order_id=str(order.id), error=str(exc))
        return retried


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class CreditDueCashbackUseCase:
    """Начисляет отложенный кэшбэк по completed-заказам через N дней после события.

    Кэшбэк при покупке не начисляется сразу — копится «отложенным» и зачисляется
    здесь, когда с даты события прошло defer_days. Идемпотентно: заказ берётся
    FOR UPDATE, помечается cashback_credited_at в той же транзакции. Возвращённые
    заказы (status=refunded) в выборку не попадают — их кэшбэк не начисляется.
    """

    _uow: UnitOfWorkProtocol
    _account_service: TicketAccountAdapter
    _finance_service: TicketFinanceAdapter
    _defer_days: int = 10

    async def execute(self) -> int:
        starts_before = datetime.now(UTC) - timedelta(days=self._defer_days)
        credited = 0
        async with self._uow as uow:
            due = await self._finance_service.get_due_cashback_orders(starts_before)
            for order in due:
                amount = order.cashback_amount()
                if amount <= 0:
                    continue
                await self._account_service.credit_showcash(order.account_id, amount)
                await self._finance_service.update_order(order.mark_cashback_credited(datetime.now(UTC)))
                credited += 1
            if credited:
                await uow.commit()
        if credited:
            logger.info("deferred_cashback_credited", count=credited)
        return credited


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ScanTicketUseCase:
    _uow: UnitOfWorkProtocol

    async def execute(self, qr_token: str, event_id: UUID) -> TicketDTO:
        from show2go.modules.ticket.domain.exceptions import TicketAlreadyUsedError, TicketWrongEventError

        async with self._uow as uow:
            ticket = await uow.tickets.get_by_qr_token(qr_token)
            if ticket is None:
                raise NotFoundError("Билет не найден")
            if ticket.event_id != event_id:
                raise TicketWrongEventError("Билет не относится к этому событию")

            updated = ticket.mark_used()
            await uow.tickets.update(updated)
            await uow.commit()

        logger.info("ticket_scanned", ticket_id=ticket.id)
        return _to_dto(updated)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetAccountTicketsUseCase:
    _uow: UnitOfWorkProtocol
    _event_service: TicketEventAdapter

    async def execute(self, account_id: UUID, limit: int = 20, offset: int = 0) -> list[TicketDTO]:
        async with self._uow as uow:
            tickets = await uow.tickets.get_by_account(account_id, limit=limit, offset=offset)

        dtos = [_to_dto(t) for t in tickets]
        if not dtos:
            return dtos

        unique_ids = list({t.event_id for t in dtos})
        try:
            events = await self._event_service.get_events_by_ids(unique_ids)
        except Exception as exc:
            logger.warning("get_events_by_ids_failed", error=str(exc))
            return dtos

        events_map = {e.id: e for e in events}
        import dataclasses
        return [dataclasses.replace(t, event=events_map.get(t.event_id)) for t in dtos]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetEventTicketsUseCase:
    """Список посетителей события — для организатора."""

    _uow: UnitOfWorkProtocol

    async def execute(self, event_id: UUID) -> list[TicketDTO]:
        async with self._uow as uow:
            tickets = await uow.tickets.get_by_event(event_id)
            return [_to_dto(t) for t in tickets]
