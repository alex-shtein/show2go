"""Интеграционные тесты асинхронного флоу покупки (init → finalize/sweep).

Реальная БД (все модули на одной сессии), платёжный шлюз — фейковый.
"""

from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import text

from show2go.modules.account.application.dtos.profile import CreateProfileDTO
from show2go.modules.account.application.use_cases.profile import (
    ActivateOrganizerUseCase,
    CreateProfileUseCase,
    CreditBalanceUseCase,
)
from show2go.modules.account.domain.value_objects.enums import Gender
from show2go.modules.account.infrastructure.db.uow import SqlAlchemyUoW as AccountUoW
from show2go.modules.event.application.dtos.event import CreateEventDTO, CreateTierDTO
from show2go.modules.event.application.use_cases.event import (
    ApproveModerationUseCase,
    CreateEventUseCase,
    GetEventUseCase,
    PublishEventUseCase,
)
from show2go.modules.event.infrastructure.db.uow import SqlAlchemyUoW as EventUoW
from show2go.modules.finance.application.interfaces.payment import PaymentInitResult, PaymentStatusResult
from show2go.modules.finance.infrastructure.db.uow import SqlAlchemyUoW as FinanceUoW
from show2go.modules.ticket.application.exceptions import ConflictError
from show2go.modules.ticket.application.dtos.ticket import PurchaseTicketDTO
from show2go.modules.ticket.application.use_cases.ticket import (
    CreditDueCashbackUseCase,
    FinalizePurchaseUseCase,
    RetryStuckDepositsUseCase,
    PurchaseTicketUseCase,
    SweepExpiredOrdersUseCase,
)
from show2go.modules.ticket.infrastructure.adapters.account_adapter import TicketAccountAdapter
from show2go.modules.ticket.infrastructure.adapters.event_adapter import TicketEventAdapter
from show2go.modules.ticket.infrastructure.adapters.finance_adapter import TicketFinanceAdapter
from show2go.modules.finance.infrastructure.exceptions import PaymentGatewayError


@dataclass
class FakeGateway:
    """Управляемый шлюз: тестом задаётся исход платежа."""

    held: bool = False
    completed: bool = False
    failed: bool = False
    raise_on_create: bool = False
    deposit_fails: bool = False
    deposited: list = field(default_factory=list)
    reversed_: list = field(default_factory=list)

    receipts: list = field(default_factory=list)

    async def create_payment(self, amount, order_id, receipt):
        self.receipts.append(receipt)
        if self.raise_on_create:
            raise PaymentGatewayError("банк недоступен")
        return PaymentInitResult(gateway_payment_id=f"bank-{order_id}", payment_url=f"https://bank/pay/{order_id}")

    async def get_payment_status(self, gateway_payment_id):
        return PaymentStatusResult(
            gateway_payment_id=gateway_payment_id,
            is_held=self.held,
            is_completed=self.completed,
            is_failed=self.failed,
        )

    async def deposit(self, gateway_payment_id, amount):
        if self.deposit_fails:
            raise PaymentGatewayError("банк не принял списание")
        self.deposited.append((gateway_payment_id, amount))
        self.completed = True

    async def reverse(self, gateway_payment_id):
        self.reversed_.append(gateway_payment_id)

    async def refund(self, gateway_payment_id, amount):
        pass


@pytest.fixture(autouse=True)
async def clean_payment_tables(session_factory):
    s = session_factory()
    try:
        await s.execute(text(
            "TRUNCATE TABLE finance.payment_orders, finance.transactions, "
            "tickets.tickets, events.ticket_tiers, events.events, accounts.profiles, "
            "accounts.applied_transactions RESTART IDENTITY CASCADE"
        ))
        await s.commit()
    finally:
        await s.close()
    yield


@pytest.fixture
async def ctx(session_factory):
    """Все UoW/адаптеры/use cases на одной сессии + фейковый шлюз."""
    session = session_factory()
    gateway = FakeGateway()
    account_uow = AccountUoW(_session=session)
    event_uow = EventUoW(_session=session)
    finance_uow = FinanceUoW(_session=session)
    from show2go.modules.ticket.infrastructure.db.uow import SqlAlchemyUnitOfWork as TicketUoW
    ticket_uow = TicketUoW(session)

    account_adapter = TicketAccountAdapter(account_uow)
    event_adapter = TicketEventAdapter(event_uow)
    finance_adapter = TicketFinanceAdapter(finance_uow)

    class Ctx:
        pass

    c = Ctx()
    c.session = session
    c.gateway = gateway
    c.account_uow = account_uow
    c.event_uow = event_uow
    c.finance_uow = finance_uow
    c.ticket_uow = ticket_uow
    c.purchase = PurchaseTicketUseCase(
        _uow=ticket_uow, _account_service=account_adapter, _event_service=event_adapter,
        _finance_service=finance_adapter, _payment_gateway=gateway, _order_ttl_minutes=20,
    )
    c.finalize = FinalizePurchaseUseCase(
        _uow=ticket_uow, _account_service=account_adapter, _event_service=event_adapter,
        _finance_service=finance_adapter, _payment_gateway=gateway,
    )
    c.sweep = SweepExpiredOrdersUseCase(
        _uow=ticket_uow, _account_service=account_adapter, _event_service=event_adapter,
        _finance_service=finance_adapter, _payment_gateway=gateway,
    )
    c.retry_stuck = RetryStuckDepositsUseCase(_finance_service=finance_adapter, _finalize=c.finalize)
    c.credit_cashback = CreditDueCashbackUseCase(
        _uow=ticket_uow, _account_service=account_adapter, _finance_service=finance_adapter, _defer_days=10,
    )
    try:
        yield c
    finally:
        await session.close()


async def _make_buyer(ctx, showcash: Decimal = Decimal("0")):
    suffix = uuid4().hex[:8]
    dto = CreateProfileDTO(
        account_id=uuid4(),
        email=f"buyer_{suffix}@example.com",
        username=f"buyer_{suffix}",
        first_name="Тест",
        last_name="Покупатель",
        gender=Gender.M,
        birth_date=None,
    )
    await CreateProfileUseCase(_uow=ctx.account_uow).execute(dto)
    if showcash > 0:
        await CreditBalanceUseCase(_uow=ctx.account_uow).execute(account_id=dto.account_id, amount=showcash)
    return dto.account_id


async def _make_organizer(ctx):
    """Организатор с реквизитами — без ИНН/наименования продажа не проходит (чек)."""
    suffix = uuid4().hex[:8]
    account_id = uuid4()
    await CreateProfileUseCase(_uow=ctx.account_uow).execute(CreateProfileDTO(
        account_id=account_id,
        email=f"org_{suffix}@example.com",
        username=f"org_{suffix}",
        first_name="Орг",
        last_name="Тестов",
        gender=Gender.M,
        birth_date=None,
    ))
    await ActivateOrganizerUseCase(_uow=ctx.account_uow).execute(
        account_id=account_id,
        brand_name="Тестовый организатор",
        inn="7701234567",
        description=None,
        logo_url=None,
        website_url=None,
        legal_name="ООО «Тестовый организатор»",
    )
    return account_id


async def _make_event_with_tier(ctx, price: Decimal = Decimal("2000"), total: int = 10):
    organizer_id = await _make_organizer(ctx)
    created = await CreateEventUseCase(_uow=ctx.event_uow).execute(CreateEventDTO(
        organizer_id=organizer_id,
        title="Тестовый концерт",
        description="описание",
        categories=["музыка"],
        venue_address="ул. Тест, 1",
        city="Москва",
        starts_at=datetime.now(UTC) + timedelta(days=10),
        tiers=[CreateTierDTO(name="Стандарт", description="", price=price, total=total)],
    ))
    await ApproveModerationUseCase(_uow=ctx.event_uow).execute(created.id)
    await PublishEventUseCase(_uow=ctx.event_uow).execute(created.id, organizer_id)
    event = await GetEventUseCase(_uow=ctx.event_uow).execute(created.id)
    return event.id, event.tiers[0].id


async def _tier_left(ctx, event_id) -> int:
    event = await GetEventUseCase(_uow=ctx.event_uow).execute(event_id)
    return event.tiers[0].left


async def _showcash(ctx, account_id) -> Decimal:
    profile = await ctx.account_uow.profiles.get_by_id(account_id)
    return Decimal(str(profile.showcash_balance))


# ── init ───────────────────────────────────────────────────────────────────────

async def test_init_returns_payment_url_and_reserves_slot(ctx):
    buyer = await _make_buyer(ctx)
    event_id, tier_id = await _make_event_with_tier(ctx)

    result = await ctx.purchase.execute(PurchaseTicketDTO(event_id=event_id, account_id=buyer, tier_id=tier_id))

    assert result.status == "pending"
    assert result.payment_url and result.order_id
    assert await _tier_left(ctx, event_id) == 9
    order = await ctx.finance_uow.payment_orders.get_by_id(result.order_id)
    assert order.status == "pending"
    assert order.bank_order_id == f"bank-{result.order_id}"


async def test_init_passes_fiscal_receipt_to_gateway(ctx):
    """Корзина уходит банку при регистрации: сумма, email покупателя, поставщик."""
    buyer = await _make_buyer(ctx)
    event_id, tier_id = await _make_event_with_tier(ctx, price=Decimal("2000"))

    await ctx.purchase.execute(PurchaseTicketDTO(event_id=event_id, account_id=buyer, tier_id=tier_id))

    receipt = ctx.gateway.receipts[0]
    assert receipt.amount == Decimal("2000")
    assert receipt.customer_email.startswith("buyer_")
    assert receipt.supplier_inn == "7701234567"
    assert receipt.supplier_name == "ООО «Тестовый организатор»"
    assert receipt.item_name.startswith("Тестовый концерт | ")
    assert receipt.item_name.endswith("| Москва, ул. Тест, 1 | Стандарт")
    assert len(receipt.item_name) <= 128


async def test_init_showcash_discount_receipt_on_rub_part_only(ctx):
    """ShowCash — скидка: в чек попадает только рублёвая часть."""
    buyer = await _make_buyer(ctx, showcash=Decimal("500"))
    event_id, tier_id = await _make_event_with_tier(ctx, price=Decimal("2000"))

    await ctx.purchase.execute(
        PurchaseTicketDTO(event_id=event_id, account_id=buyer, tier_id=tier_id, use_showcash=True)
    )

    assert ctx.gateway.receipts[0].amount == Decimal("1500")


async def test_init_without_organizer_requisites_rejected(ctx):
    """Страховка гейта модерации: без ИНН/наименования организатора продажи нет."""
    buyer = await _make_buyer(ctx)
    event_id, tier_id = await _make_event_with_tier(ctx)
    event = await GetEventUseCase(_uow=ctx.event_uow).execute(event_id)
    organizer = await ctx.account_uow.organizers.get_by_account_id(event.organizer_id)
    await ctx.account_uow.organizers.update(replace(organizer, inn=None))
    await ctx.account_uow.commit()

    with pytest.raises(ConflictError):
        await ctx.purchase.execute(PurchaseTicketDTO(event_id=event_id, account_id=buyer, tier_id=tier_id))


async def test_init_full_showcash_issues_ticket_immediately(ctx):
    buyer = await _make_buyer(ctx, showcash=Decimal("5000"))
    event_id, tier_id = await _make_event_with_tier(ctx, price=Decimal("2000"))

    result = await ctx.purchase.execute(
        PurchaseTicketDTO(event_id=event_id, account_id=buyer, tier_id=tier_id, use_showcash=True)
    )

    assert result.status == "completed"
    assert result.ticket is not None
    assert await _showcash(ctx, buyer) == Decimal("3000")
    assert await _tier_left(ctx, event_id) == 9


async def test_free_event_one_ticket_per_account(ctx):
    """Бесплатное событие (0 ₽): первый билет выдаётся, второй отбивается, слот не тратится."""
    buyer = await _make_buyer(ctx)
    event_id, tier_id = await _make_event_with_tier(ctx, price=Decimal("0"), total=10)

    first = await ctx.purchase.execute(PurchaseTicketDTO(event_id=event_id, account_id=buyer, tier_id=tier_id))
    assert first.status == "completed" and first.ticket is not None
    assert await _tier_left(ctx, event_id) == 9

    with pytest.raises(ConflictError):
        await ctx.purchase.execute(PurchaseTicketDTO(event_id=event_id, account_id=buyer, tier_id=tier_id))
    assert await _tier_left(ctx, event_id) == 9  # слот не списался на отклонённой попытке


async def test_free_event_different_accounts_ok(ctx):
    """Разным аккаунтам бесплатный билет на одно событие — можно."""
    a = await _make_buyer(ctx)
    b = await _make_buyer(ctx)
    event_id, tier_id = await _make_event_with_tier(ctx, price=Decimal("0"))

    assert (await ctx.purchase.execute(PurchaseTicketDTO(event_id=event_id, account_id=a, tier_id=tier_id))).status == "completed"
    assert (await ctx.purchase.execute(PurchaseTicketDTO(event_id=event_id, account_id=b, tier_id=tier_id))).status == "completed"


async def test_init_bank_error_compensates(ctx):
    buyer = await _make_buyer(ctx, showcash=Decimal("500"))
    event_id, tier_id = await _make_event_with_tier(ctx, price=Decimal("2000"))
    ctx.gateway.raise_on_create = True

    with pytest.raises(PaymentGatewayError):
        await ctx.purchase.execute(
            PurchaseTicketDTO(event_id=event_id, account_id=buyer, tier_id=tier_id, use_showcash=True)
        )

    assert await _tier_left(ctx, event_id) == 10       # слот возвращён
    assert await _showcash(ctx, buyer) == Decimal("500")  # ShowCash возвращён


# ── finalize ───────────────────────────────────────────────────────────────────

async def test_finalize_held_issues_ticket_and_deposits(ctx):
    buyer = await _make_buyer(ctx, showcash=Decimal("500"))
    event_id, tier_id = await _make_event_with_tier(ctx, price=Decimal("2000"))
    init = await ctx.purchase.execute(
        PurchaseTicketDTO(event_id=event_id, account_id=buyer, tier_id=tier_id, use_showcash=True)
    )
    ctx.gateway.held = True  # юзер оплатил, банк захолдировал

    result = await ctx.finalize.execute(init.order_id)

    assert result.status == "completed"
    assert result.ticket is not None
    assert result.ticket.currency == "rub"
    assert result.ticket.price_paid == 2000.0
    assert len(ctx.gateway.deposited) == 1
    assert ctx.gateway.deposited[0][1] == Decimal("1500.00")  # 2000 − 500 showcash
    order = await ctx.finance_uow.payment_orders.get_by_id(init.order_id)
    assert order.status == "completed"
    assert order.ticket_id == result.ticket.id


async def test_finalize_is_idempotent(ctx):
    buyer = await _make_buyer(ctx)
    event_id, tier_id = await _make_event_with_tier(ctx)
    init = await ctx.purchase.execute(PurchaseTicketDTO(event_id=event_id, account_id=buyer, tier_id=tier_id))
    ctx.gateway.held = True

    first = await ctx.finalize.execute(init.order_id)
    second = await ctx.finalize.execute(init.order_id)

    assert first.status == second.status == "completed"
    assert first.ticket.id == second.ticket.id
    assert await _tier_left(ctx, event_id) == 9  # слот списан ровно один раз


async def test_finalize_on_refunded_order_is_noop(ctx, session_factory):
    """Callback банка с operation=refunded по уже возвращённому заказу — идемпотентный
    ответ, а не падение (заказ в терминальном refunded)."""
    buyer = await _make_buyer(ctx)
    event_id, tier_id = await _make_event_with_tier(ctx)
    init = await ctx.purchase.execute(PurchaseTicketDTO(event_id=event_id, account_id=buyer, tier_id=tier_id))
    ctx.gateway.held = True
    await ctx.finalize.execute(init.order_id)  # → completed
    # переводим заказ в refunded напрямую
    s = session_factory()
    try:
        await s.execute(text("UPDATE finance.payment_orders SET status='refunded' WHERE id = :oid"),
                        {"oid": str(init.order_id)})
        await s.commit()
    finally:
        await s.close()

    result = await ctx.finalize.execute(init.order_id)
    assert result.status == "refunded"


async def test_finalize_failed_compensates(ctx):
    buyer = await _make_buyer(ctx, showcash=Decimal("500"))
    event_id, tier_id = await _make_event_with_tier(ctx, price=Decimal("2000"))
    init = await ctx.purchase.execute(
        PurchaseTicketDTO(event_id=event_id, account_id=buyer, tier_id=tier_id, use_showcash=True)
    )
    ctx.gateway.failed = True  # банк отклонил

    result = await ctx.finalize.execute(init.order_id)

    assert result.status == "failed"
    assert await _tier_left(ctx, event_id) == 10
    assert await _showcash(ctx, buyer) == Decimal("500")


async def test_finalize_pending_stays_pending(ctx):
    buyer = await _make_buyer(ctx)
    event_id, tier_id = await _make_event_with_tier(ctx)
    init = await ctx.purchase.execute(PurchaseTicketDTO(event_id=event_id, account_id=buyer, tier_id=tier_id))
    # шлюз: ни held, ни failed — юзер ещё на форме

    result = await ctx.finalize.execute(init.order_id)

    assert result.status == "pending"
    assert await _tier_left(ctx, event_id) == 9  # слот всё ещё удержан


# ── sweep ──────────────────────────────────────────────────────────────────────

async def test_sweep_expires_stale_orders(ctx, session_factory):
    buyer = await _make_buyer(ctx, showcash=Decimal("300"))
    event_id, tier_id = await _make_event_with_tier(ctx, price=Decimal("2000"))
    init = await ctx.purchase.execute(
        PurchaseTicketDTO(event_id=event_id, account_id=buyer, tier_id=tier_id, use_showcash=True)
    )
    # состариваем заказ напрямую в БД
    s = session_factory()
    try:
        await s.execute(text(
            "UPDATE finance.payment_orders SET expires_at = now() - interval '1 minute' WHERE id = :oid"
        ), {"oid": str(init.order_id)})
        await s.commit()
    finally:
        await s.close()

    swept = await ctx.sweep.execute()

    assert swept == 1
    order = await ctx.finance_uow.payment_orders.get_by_id(init.order_id)
    assert order.status == "expired"
    assert await _tier_left(ctx, event_id) == 10
    assert await _showcash(ctx, buyer) == Decimal("300")


async def test_retry_stuck_deposits_finishes_held_order(ctx, session_factory):
    """Заказ завис в held (билет выдан, deposit не прошёл) — фон добивает списание."""
    buyer = await _make_buyer(ctx)
    event_id, tier_id = await _make_event_with_tier(ctx, price=Decimal("2000"))
    init = await ctx.purchase.execute(PurchaseTicketDTO(event_id=event_id, account_id=buyer, tier_id=tier_id))
    ctx.gateway.held = True
    ctx.gateway.deposit_fails = True
    await ctx.finalize.execute(init.order_id)
    assert (await ctx.finance_uow.payment_orders.get_by_id(init.order_id)).status == "held"

    # состариваем заказ, чтобы попал в выборку зависших
    s = session_factory()
    try:
        await s.execute(text(
            "UPDATE finance.payment_orders SET created_at = now() - interval '30 minutes' WHERE id = :oid"
        ), {"oid": str(init.order_id)})
        await s.commit()
    finally:
        await s.close()

    ctx.gateway.deposit_fails = False  # банк ожил
    retried = await ctx.retry_stuck.execute()

    assert retried == 1
    assert (await ctx.finance_uow.payment_orders.get_by_id(init.order_id)).status == "completed"
    assert len(ctx.gateway.deposited) == 1


async def test_retry_stuck_deposits_ignores_fresh_orders(ctx):
    buyer = await _make_buyer(ctx)
    event_id, tier_id = await _make_event_with_tier(ctx)
    init = await ctx.purchase.execute(PurchaseTicketDTO(event_id=event_id, account_id=buyer, tier_id=tier_id))
    ctx.gateway.held = True
    ctx.gateway.deposit_fails = True
    await ctx.finalize.execute(init.order_id)

    assert await ctx.retry_stuck.execute() == 0


# ── отложенный кэшбэк ────────────────────────────────────────────────────────

async def _complete_paid_order(ctx, price=Decimal("2000")):
    """Покупка + finalize (held→completed): возвращает (order_id, buyer)."""
    buyer = await _make_buyer(ctx)
    event_id, tier_id = await _make_event_with_tier(ctx, price=price)
    init = await ctx.purchase.execute(PurchaseTicketDTO(event_id=event_id, account_id=buyer, tier_id=tier_id))
    ctx.gateway.held = True
    await ctx.finalize.execute(init.order_id)
    return init.order_id, buyer


async def _set_order_cashback(session_factory, order_id, percent, starts_days_ago):
    s = session_factory()
    try:
        await s.execute(text(
            "UPDATE finance.payment_orders SET cashback_percent = :p, "
            "event_starts_at = now() - make_interval(days => :d) WHERE id = :oid"
        ), {"p": percent, "d": starts_days_ago, "oid": str(order_id)})
        await s.commit()
    finally:
        await s.close()


async def test_cashback_not_credited_immediately(ctx):
    """При покупке кэшбэк не начисляется сразу — только отложенно."""
    order_id, buyer = await _complete_paid_order(ctx)
    assert await _showcash(ctx, buyer) == Decimal("0")


async def test_deferred_cashback_credited_after_defer_period(ctx, session_factory):
    order_id, buyer = await _complete_paid_order(ctx, price=Decimal("2000"))
    await _set_order_cashback(session_factory, order_id, percent=10, starts_days_ago=11)

    credited = await ctx.credit_cashback.execute()

    assert credited == 1
    assert await _showcash(ctx, buyer) == Decimal("200")  # 10% от 2000
    # идемпотентно: повторный прогон ничего не начисляет
    assert await ctx.credit_cashback.execute() == 0
    assert await _showcash(ctx, buyer) == Decimal("200")


async def test_deferred_cashback_not_before_due(ctx, session_factory):
    order_id, buyer = await _complete_paid_order(ctx, price=Decimal("2000"))
    await _set_order_cashback(session_factory, order_id, percent=10, starts_days_ago=5)  # < 10 дней

    assert await ctx.credit_cashback.execute() == 0
    assert await _showcash(ctx, buyer) == Decimal("0")


async def test_deferred_cashback_skipped_for_refunded(ctx, session_factory):
    order_id, buyer = await _complete_paid_order(ctx, price=Decimal("2000"))
    await _set_order_cashback(session_factory, order_id, percent=10, starts_days_ago=11)
    s = session_factory()
    try:
        await s.execute(text("UPDATE finance.payment_orders SET status='refunded' WHERE id = :oid"),
                        {"oid": str(order_id)})
        await s.commit()
    finally:
        await s.close()

    assert await ctx.credit_cashback.execute() == 0
    assert await _showcash(ctx, buyer) == Decimal("0")
