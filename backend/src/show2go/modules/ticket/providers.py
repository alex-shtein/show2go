"""DI провайдеры ticket-service."""

from dishka import Provider, Scope, provide
from sqlalchemy.ext.asyncio import AsyncSession

from show2go.modules.ticket.application.interfaces.uow import UnitOfWorkProtocol
from show2go.modules.ticket.application.use_cases.scanner_link import (
    ActivateScannerLinkUseCase,
    CreateScannerLinkUseCase,
    DeactivateScannerLinkUseCase,
    ListScannerLinksUseCase,
    ScanWithSessionUseCase,
)
from show2go.modules.ticket.application.use_cases.agent_report import (
    GetEventAgentReportUseCase,
    ListPayoutEventsUseCase,
    MarkPayoutPaidUseCase,
    UnmarkPayoutPaidUseCase,
)
from show2go.modules.ticket.application.use_cases.refund import (
    ConfirmRefundUseCase,
    GetMyRefundRequestsUseCase,
    ListRefundRequestsUseCase,
    RejectRefundUseCase,
    RequestRefundUseCase,
)
from show2go.modules.ticket.application.use_cases.ticket import (
    FinalizePurchaseUseCase,
    GetAccountTicketsUseCase,
    GetEventTicketsUseCase,
    PurchaseTicketUseCase,
    ScanTicketUseCase,
    CreditDueCashbackUseCase,
    RetryStuckDepositsUseCase,
    SweepExpiredOrdersUseCase,
)
from show2go.modules.ticket.infrastructure.db.uow import SqlAlchemyUnitOfWork
from show2go.modules.ticket.infrastructure.adapters.account_adapter import TicketAccountAdapter
from show2go.modules.ticket.infrastructure.adapters.event_adapter import TicketEventAdapter
from show2go.modules.ticket.infrastructure.adapters.finance_adapter import TicketFinanceAdapter
from show2go.config.settings import Settings
from show2go.modules.account.application.interfaces.uow import UoWProtocol as AccountUoW
from show2go.modules.event.infrastructure.db.uow import SqlAlchemyUoW as EventUoW
from show2go.modules.auth.application.interfaces.email import EmailServiceProtocol
from show2go.modules.finance.application.interfaces.payment import PaymentGatewayProtocol
from show2go.modules.finance.application.interfaces.uow import UoWProtocol as FinanceUoW


class UoWProvider(Provider):
    @provide(scope=Scope.REQUEST)
    def get_uow(self, session: AsyncSession) -> UnitOfWorkProtocol:
        return SqlAlchemyUnitOfWork(session)  # type: ignore[return-value]


class InfrastructureProvider(Provider):
    """In-process адаптеры на общей request-сессии (вместо httpx-клиентов)."""

    @provide(scope=Scope.REQUEST)
    def account_adapter(self, account_uow: AccountUoW) -> TicketAccountAdapter:
        return TicketAccountAdapter(account_uow)

    @provide(scope=Scope.REQUEST)
    def event_adapter(self, event_uow: EventUoW) -> TicketEventAdapter:
        return TicketEventAdapter(event_uow)

    @provide(scope=Scope.REQUEST)
    def finance_adapter(self, finance_uow: FinanceUoW) -> TicketFinanceAdapter:
        return TicketFinanceAdapter(finance_uow)


class UseCaseProvider(Provider):
    @provide(scope=Scope.REQUEST)
    def purchase_ticket(
        self,
        uow: UnitOfWorkProtocol,
        account: TicketAccountAdapter,
        event: TicketEventAdapter,
        finance: TicketFinanceAdapter,
        gateway: PaymentGatewayProtocol,
        settings: Settings,
    ) -> PurchaseTicketUseCase:
        return PurchaseTicketUseCase(
            _uow=uow,
            _account_service=account,
            _event_service=event,
            _finance_service=finance,
            _payment_gateway=gateway,
            _order_ttl_minutes=settings.payment_order_ttl_minutes,
        )

    @provide(scope=Scope.REQUEST)
    def finalize_purchase(
        self,
        uow: UnitOfWorkProtocol,
        account: TicketAccountAdapter,
        event: TicketEventAdapter,
        finance: TicketFinanceAdapter,
        gateway: PaymentGatewayProtocol,
    ) -> FinalizePurchaseUseCase:
        return FinalizePurchaseUseCase(
            _uow=uow,
            _account_service=account,
            _event_service=event,
            _finance_service=finance,
            _payment_gateway=gateway,
        )

    @provide(scope=Scope.REQUEST)
    def sweep_expired_orders(
        self,
        uow: UnitOfWorkProtocol,
        account: TicketAccountAdapter,
        event: TicketEventAdapter,
        finance: TicketFinanceAdapter,
        gateway: PaymentGatewayProtocol,
    ) -> SweepExpiredOrdersUseCase:
        return SweepExpiredOrdersUseCase(
            _uow=uow,
            _account_service=account,
            _event_service=event,
            _finance_service=finance,
            _payment_gateway=gateway,
        )

    @provide(scope=Scope.REQUEST)
    def retry_stuck_deposits(
        self,
        finance: TicketFinanceAdapter,
        finalize: FinalizePurchaseUseCase,
    ) -> RetryStuckDepositsUseCase:
        return RetryStuckDepositsUseCase(_finance_service=finance, _finalize=finalize)

    @provide(scope=Scope.REQUEST)
    def credit_due_cashback(
        self,
        uow: UnitOfWorkProtocol,
        account: TicketAccountAdapter,
        finance: TicketFinanceAdapter,
    ) -> CreditDueCashbackUseCase:
        return CreditDueCashbackUseCase(_uow=uow, _account_service=account, _finance_service=finance)

    @provide(scope=Scope.REQUEST)
    def scan_ticket(self, uow: UnitOfWorkProtocol) -> ScanTicketUseCase:
        return ScanTicketUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def request_refund(
        self,
        uow: UnitOfWorkProtocol,
        event: TicketEventAdapter,
        finance: TicketFinanceAdapter,
    ) -> RequestRefundUseCase:
        return RequestRefundUseCase(_uow=uow, _event_service=event, _finance_service=finance)

    @provide(scope=Scope.REQUEST)
    def get_my_refund_requests(self, uow: UnitOfWorkProtocol) -> GetMyRefundRequestsUseCase:
        return GetMyRefundRequestsUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def list_refund_requests(
        self, uow: UnitOfWorkProtocol, finance: TicketFinanceAdapter,
    ) -> ListRefundRequestsUseCase:
        return ListRefundRequestsUseCase(_uow=uow, _finance_service=finance)

    @provide(scope=Scope.REQUEST)
    def reject_refund(
        self, uow: UnitOfWorkProtocol, email_service: EmailServiceProtocol
    ) -> RejectRefundUseCase:
        return RejectRefundUseCase(_uow=uow, _email_service=email_service)

    @provide(scope=Scope.REQUEST)
    def event_agent_report(
        self, uow: UnitOfWorkProtocol, account: TicketAccountAdapter, event: TicketEventAdapter,
    ) -> GetEventAgentReportUseCase:
        return GetEventAgentReportUseCase(_uow=uow, _account_service=account, _event_service=event)

    @provide(scope=Scope.REQUEST)
    def list_payout_events(
        self, uow: UnitOfWorkProtocol, account: TicketAccountAdapter, event: TicketEventAdapter,
    ) -> ListPayoutEventsUseCase:
        return ListPayoutEventsUseCase(_uow=uow, _account_service=account, _event_service=event)

    @provide(scope=Scope.REQUEST)
    def mark_payout_paid(self, uow: UnitOfWorkProtocol) -> MarkPayoutPaidUseCase:
        return MarkPayoutPaidUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def unmark_payout_paid(self, uow: UnitOfWorkProtocol) -> UnmarkPayoutPaidUseCase:
        return UnmarkPayoutPaidUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def confirm_refund(
        self,
        uow: UnitOfWorkProtocol,
        account: TicketAccountAdapter,
        event: TicketEventAdapter,
        finance: TicketFinanceAdapter,
        gateway: PaymentGatewayProtocol,
        email_service: EmailServiceProtocol,
    ) -> ConfirmRefundUseCase:
        return ConfirmRefundUseCase(
            _uow=uow,
            _account_service=account,
            _event_service=event,
            _finance_service=finance,
            _payment_gateway=gateway,
            _email_service=email_service,
        )

    @provide(scope=Scope.REQUEST)
    def get_account_tickets(self, uow: UnitOfWorkProtocol, event: TicketEventAdapter) -> GetAccountTicketsUseCase:
        return GetAccountTicketsUseCase(_uow=uow, _event_service=event)

    @provide(scope=Scope.REQUEST)
    def get_event_tickets(self, uow: UnitOfWorkProtocol) -> GetEventTicketsUseCase:
        return GetEventTicketsUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def create_scanner_link(self, uow: UnitOfWorkProtocol) -> CreateScannerLinkUseCase:
        return CreateScannerLinkUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def list_scanner_links(self, uow: UnitOfWorkProtocol) -> ListScannerLinksUseCase:
        return ListScannerLinksUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def activate_scanner_link(self, uow: UnitOfWorkProtocol) -> ActivateScannerLinkUseCase:
        return ActivateScannerLinkUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def deactivate_scanner_link(self, uow: UnitOfWorkProtocol) -> DeactivateScannerLinkUseCase:
        return DeactivateScannerLinkUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def scan_with_session(self, uow: UnitOfWorkProtocol) -> ScanWithSessionUseCase:
        return ScanWithSessionUseCase(_uow=uow)


def get_providers() -> list:
    return [UoWProvider(), InfrastructureProvider(), UseCaseProvider()]

