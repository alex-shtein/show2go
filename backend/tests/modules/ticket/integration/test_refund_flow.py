"""Интеграционные тесты флоу возврата (запрос → подтверждение-сага / отказ).

Реальная БД (все модули на одной сессии), платёжный шлюз — фейковый.
Возврат зеркалит покупку: банк refund + возврат ShowCash + аннулирование
кэшбэка + освобождение слота + транзакция REFUND.
"""

from dataclasses import dataclass, field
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
from show2go.modules.ticket.application.dtos.ticket import PurchaseTicketDTO
from show2go.modules.ticket.application.exceptions import ConflictError, NotFoundError
from show2go.modules.ticket.application.use_cases.refund import (
    ConfirmRefundUseCase,
    ListRefundRequestsUseCase,
    RejectRefundUseCase,
    RequestRefundUseCase,
)
from show2go.modules.ticket.application.use_cases.ticket import FinalizePurchaseUseCase, PurchaseTicketUseCase
from show2go.modules.ticket.infrastructure.adapters.account_adapter import TicketAccountAdapter
from show2go.modules.ticket.infrastructure.adapters.event_adapter import TicketEventAdapter
from show2go.modules.ticket.infrastructure.adapters.finance_adapter import TicketFinanceAdapter


@dataclass
class FakeEmail:
    """Фейковый email-сервис: собирает отправленные письма."""

    confirmed: list = field(default_factory=list)
    rejected: list = field(default_factory=list)

    async def send_refund_confirmed_email(self, to, event_title, amount_rub, comment=None):
        self.confirmed.append((to, event_title, amount_rub))

    async def send_refund_rejected_email(self, to, event_title, comment):
        self.rejected.append((to, event_title, comment))


@dataclass
class FakeGateway:
    held: bool = False
    completed: bool = False
    failed: bool = False
    deposited: list = field(default_factory=list)
    refunded: list = field(default_factory=list)

    receipts: list = field(default_factory=list)

    async def create_payment(self, amount, order_id, receipt):
        self.receipts.append(receipt)
        return PaymentInitResult(gateway_payment_id=f"bank-{order_id}", payment_url=f"https://bank/pay/{order_id}")

    async def get_payment_status(self, gateway_payment_id):
        return PaymentStatusResult(
            gateway_payment_id=gateway_payment_id,
            is_held=self.held,
            is_completed=self.completed,
            is_failed=self.failed,
        )

    async def deposit(self, gateway_payment_id, amount):
        self.deposited.append((gateway_payment_id, amount))
        self.completed = True

    async def reverse(self, gateway_payment_id):
        pass

    async def refund(self, gateway_payment_id, amount):
        self.refunded.append((gateway_payment_id, amount))


@pytest.fixture(autouse=True)
async def clean_tables(session_factory):
    s = session_factory()
    try:
        await s.execute(text(
            "TRUNCATE TABLE tickets.refund_requests, finance.payment_orders, finance.transactions, "
            "tickets.tickets, events.ticket_tiers, events.events, accounts.profiles, "
            "accounts.applied_transactions RESTART IDENTITY CASCADE"
        ))
        await s.commit()
    finally:
        await s.close()
    yield


@pytest.fixture
async def ctx(session_factory):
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
    c.request_refund = RequestRefundUseCase(
        _uow=ticket_uow, _event_service=event_adapter, _finance_service=finance_adapter,
    )
    c.list_refunds = ListRefundRequestsUseCase(_uow=ticket_uow, _finance_service=finance_adapter)
    email = FakeEmail()
    c.email = email
    c.reject_refund = RejectRefundUseCase(_uow=ticket_uow, _email_service=email)
    c.confirm_refund = ConfirmRefundUseCase(
        _uow=ticket_uow, _account_service=account_adapter, _event_service=event_adapter,
        _finance_service=finance_adapter, _payment_gateway=gateway, _email_service=email,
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


async def _buy_and_finalize(ctx, buyer, event_id, tier_id, use_showcash=False):
    """Полный цикл покупки до completed-заказа (held → deposit)."""
    init = await ctx.purchase.execute(
        PurchaseTicketDTO(event_id=event_id, account_id=buyer, tier_id=tier_id, use_showcash=use_showcash)
    )
    ctx.gateway.held = True
    result = await ctx.finalize.execute(init.order_id)
    return result.ticket


# ── запрос возврата ──────────────────────────────────────────────────────────────

async def test_request_refund_creates_new_request(ctx):
    buyer = await _make_buyer(ctx)
    event_id, tier_id = await _make_event_with_tier(ctx, price=Decimal("2000"))
    ticket = await _buy_and_finalize(ctx, buyer, event_id, tier_id)

    req = await ctx.request_refund.execute(ticket.id, buyer, reason="передумал")

    assert req.status == "new"
    assert req.amount_rub == Decimal("2000.00")
    assert req.reason == "передумал"
    assert req.event_title == "Тестовый концерт"
    listed = await ctx.list_refunds.execute(status="new")
    assert len(listed) == 1
    # админ-список обогащён расшифровкой платежа
    p = listed[0].payment
    assert p is not None
    assert p.order_id is not None                      # externalId для поиска в ЛК банка
    assert p.bank_order_id == f"bank-{p.order_id}"
    assert p.amount_rub == Decimal("2000.00")
    assert p.showcash_applied == Decimal("0.00")
    assert p.buyer_name == "Тест Покупатель"
    assert p.tier_name == "Стандарт"
    assert p.paid_at is not None


async def test_request_refund_used_ticket_rejected(ctx):
    buyer = await _make_buyer(ctx)
    event_id, tier_id = await _make_event_with_tier(ctx)
    ticket = await _buy_and_finalize(ctx, buyer, event_id, tier_id)
    # помечаем билет использованным напрямую
    t = await ctx.ticket_uow.tickets.get_by_id(ticket.id)
    await ctx.ticket_uow.tickets.update(t.mark_used())
    await ctx.session.commit()

    with pytest.raises(ConflictError):
        await ctx.request_refund.execute(ticket.id, buyer, reason="тест")


async def test_request_refund_twice_rejected(ctx):
    buyer = await _make_buyer(ctx)
    event_id, tier_id = await _make_event_with_tier(ctx)
    ticket = await _buy_and_finalize(ctx, buyer, event_id, tier_id)
    await ctx.request_refund.execute(ticket.id, buyer, reason="тест")

    with pytest.raises(ConflictError):
        await ctx.request_refund.execute(ticket.id, buyer, reason="тест")


async def test_request_refund_empty_reason_rejected(ctx):
    """Причина возврата обязательна."""
    buyer = await _make_buyer(ctx)
    event_id, tier_id = await _make_event_with_tier(ctx)
    ticket = await _buy_and_finalize(ctx, buyer, event_id, tier_id)
    with pytest.raises(ConflictError):
        await ctx.request_refund.execute(ticket.id, buyer, reason="   ")


async def test_request_refund_after_event_start_rejected(ctx, session_factory):
    """Возврат — только до начала мероприятия."""
    buyer = await _make_buyer(ctx)
    event_id, tier_id = await _make_event_with_tier(ctx)
    ticket = await _buy_and_finalize(ctx, buyer, event_id, tier_id)
    # событие «началось» — сдвигаем starts_at в прошлое напрямую в БД
    s = session_factory()
    try:
        await s.execute(text(
            "UPDATE events.events SET starts_at = now() - interval '1 hour' WHERE id = :eid"
        ), {"eid": str(event_id)})
        await s.commit()
    finally:
        await s.close()

    with pytest.raises(ConflictError, match="началось"):
        await ctx.request_refund.execute(ticket.id, buyer, reason="тест")


async def test_request_refund_foreign_ticket_not_found(ctx):
    buyer = await _make_buyer(ctx)
    other = await _make_buyer(ctx)
    event_id, tier_id = await _make_event_with_tier(ctx)
    ticket = await _buy_and_finalize(ctx, buyer, event_id, tier_id)

    with pytest.raises(NotFoundError):
        await ctx.request_refund.execute(ticket.id, other, reason="тест")


# ── подтверждение (сага) ─────────────────────────────────────────────────────────

async def test_confirm_refund_full_saga(ctx):
    buyer = await _make_buyer(ctx, showcash=Decimal("500"))
    event_id, tier_id = await _make_event_with_tier(ctx, price=Decimal("2000"))
    ticket = await _buy_and_finalize(ctx, buyer, event_id, tier_id, use_showcash=True)
    # после покупки: слот 9, showcash 0 (500 применено), заказ completed
    assert await _tier_left(ctx, event_id) == 9
    assert await _showcash(ctx, buyer) == Decimal("0")

    req = await ctx.request_refund.execute(ticket.id, buyer, reason="тест")
    confirmed = await ctx.confirm_refund.execute(req.id)

    assert confirmed.status == "confirmed"
    # письмо о подтверждении ушло покупателю
    assert len(ctx.email.confirmed) == 1
    assert ctx.email.confirmed[0][0] == confirmed.buyer_email
    # банк: refund рублёвой части (2000 − 500 = 1500)
    assert len(ctx.gateway.refunded) == 1
    assert ctx.gateway.refunded[0][1] == Decimal("1500.00")
    # ShowCash-часть вернулась
    assert await _showcash(ctx, buyer) == Decimal("500")
    # слот освобождён
    assert await _tier_left(ctx, event_id) == 10
    # билет помечен возвращённым
    t = await ctx.ticket_uow.tickets.get_by_id(ticket.id)
    assert t.is_refunded is True
    # заказ → refunded
    order = await ctx.finance_uow.payment_orders.get_by_ticket_id(ticket.id)
    assert order.status == "refunded"


async def test_confirm_refund_showcash_only_ticket(ctx):
    # билет полностью за ShowCash — банка нет
    buyer = await _make_buyer(ctx, showcash=Decimal("2000"))
    event_id, tier_id = await _make_event_with_tier(ctx, price=Decimal("2000"))
    result = await ctx.purchase.execute(
        PurchaseTicketDTO(event_id=event_id, account_id=buyer, tier_id=tier_id, use_showcash=True)
    )
    ticket = result.ticket  # выпущен сразу (rub_to_pay == 0)
    assert await _showcash(ctx, buyer) == Decimal("0")

    req = await ctx.request_refund.execute(ticket.id, buyer, reason="тест")
    assert req.event_title == "Тестовый концерт"  # title взят из event (заказа в банке нет)
    confirmed = await ctx.confirm_refund.execute(req.id)

    assert confirmed.status == "confirmed"
    assert ctx.gateway.refunded == []           # банк не дёргался
    assert await _showcash(ctx, buyer) == Decimal("2000")  # весь ShowCash вернулся
    assert await _tier_left(ctx, event_id) == 10


async def test_confirm_twice_rejected(ctx):
    buyer = await _make_buyer(ctx)
    event_id, tier_id = await _make_event_with_tier(ctx)
    ticket = await _buy_and_finalize(ctx, buyer, event_id, tier_id)
    req = await ctx.request_refund.execute(ticket.id, buyer, reason="тест")
    await ctx.confirm_refund.execute(req.id)

    with pytest.raises(ConflictError):
        await ctx.confirm_refund.execute(req.id)


# ── отказ ────────────────────────────────────────────────────────────────────────

async def test_reject_refund_keeps_ticket(ctx):
    buyer = await _make_buyer(ctx)
    event_id, tier_id = await _make_event_with_tier(ctx)
    ticket = await _buy_and_finalize(ctx, buyer, event_id, tier_id)
    req = await ctx.request_refund.execute(ticket.id, buyer, reason="тест")

    rejected = await ctx.reject_refund.execute(req.id, admin_comment="вне срока")

    assert rejected.status == "rejected"
    assert rejected.admin_comment == "вне срока"
    # письмо об отказе ушло покупателю с комментарием
    assert len(ctx.email.rejected) == 1
    assert ctx.email.rejected[0] == (rejected.buyer_email, rejected.event_title, "вне срока")
    t = await ctx.ticket_uow.tickets.get_by_id(ticket.id)
    assert t.is_refunded is False
    assert ctx.gateway.refunded == []
    assert await _tier_left(ctx, event_id) == 9  # слот не возвращён
