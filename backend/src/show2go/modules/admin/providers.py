"""DI провайдеры admin-service."""

from dishka import Provider, Scope, provide
from sqlalchemy.ext.asyncio import AsyncSession

from show2go.modules.admin.application.interfaces.uow import UnitOfWorkProtocol
from show2go.modules.admin.application.use_cases.admin_management import BanAccountUseCase, GetAllAccountsUseCase, GetAllAdminsUseCase, SetRoleUseCase, UnbanAccountUseCase
from show2go.modules.admin.application.use_cases.organizer_request import (
    ApproveOrganizerRequestUseCase,
    CreateOrganizerRequestUseCase,
    GetPendingRequestsUseCase,
    GetRequestsByAccountUseCase,
    RejectOrganizerRequestUseCase,
)
from show2go.modules.admin.infrastructure.db.uow import SqlAlchemyUnitOfWork
from show2go.modules.auth.application.interfaces.email import EmailServiceProtocol
from show2go.modules.admin.infrastructure.adapters.account_adapter import AdminAccountAdapter
from show2go.modules.admin.infrastructure.adapters.auth_adapter import AdminAuthAdapter
from show2go.modules.admin.infrastructure.adapters.event_adapter import AdminEventAdapter
# Целевые use cases других модулей (алиасы — у admin есть одноимённые)
from show2go.modules.account.application.use_cases.organizer import GetMyOrganizerUseCase
from show2go.modules.account.application.use_cases.profile import (
    ActivateOrganizerUseCase,
    BanAccountUseCase as AccBanUC,
    GetAllProfilesUseCase,
    GetProfilesByIdsUseCase,
    UnbanAccountUseCase as AccUnbanUC,
)
from show2go.modules.auth.application.use_cases.auth import (
    GetAllCredentialsUseCase,
    SetBannedUseCase,
    SetOrganizerUseCase,
    SetRoleUseCase as AuthSetRoleUC,
)
from show2go.modules.event.application.use_cases.event import (
    ApproveModerationUseCase,
    GetEventUseCase,
    GetModerationHistoryUseCase,
    GetPendingModerationEventsUseCase,
    RejectModerationUseCase,
)
from show2go.modules.event.application.use_cases.platform import (
    GetPlatformCashbackUseCase,
    GetPlatformCommissionUseCase,
    SetPlatformCashbackUseCase,
    SetPlatformCommissionUseCase,
)


class UoWProvider(Provider):
    @provide(scope=Scope.REQUEST)
    def get_uow(self, session: AsyncSession) -> UnitOfWorkProtocol:
        return SqlAlchemyUnitOfWork(session)


class InfrastructureProvider(Provider):
    """In-process адаптеры на общей request-сессии (вместо httpx-клиентов)."""

    @provide(scope=Scope.REQUEST)
    def get_account_client(
        self,
        get_all: GetAllProfilesUseCase,
        get_by_ids: GetProfilesByIdsUseCase,
        ban: AccBanUC,
        unban: AccUnbanUC,
        activate_organizer: ActivateOrganizerUseCase,
        get_organizer: GetMyOrganizerUseCase,
    ) -> AdminAccountAdapter:
        return AdminAccountAdapter(
            get_all, get_by_ids, ban, unban, activate_organizer, get_organizer
        )

    @provide(scope=Scope.REQUEST)
    def get_event_client(
        self,
        pending: GetPendingModerationEventsUseCase,
        approve: ApproveModerationUseCase,
        reject: RejectModerationUseCase,
        history: GetModerationHistoryUseCase,
        get_cashback: GetPlatformCashbackUseCase,
        set_cashback: SetPlatformCashbackUseCase,
        get_commission: GetPlatformCommissionUseCase,
        set_commission: SetPlatformCommissionUseCase,
        get_event: GetEventUseCase,
    ) -> AdminEventAdapter:
        return AdminEventAdapter(
            pending, approve, reject, history, get_cashback, set_cashback,
            get_commission, set_commission, get_event,
        )

    @provide(scope=Scope.REQUEST)
    def get_auth_client(
        self,
        set_role: AuthSetRoleUC,
        set_banned: SetBannedUseCase,
        set_organizer: SetOrganizerUseCase,
        get_all: GetAllCredentialsUseCase,
    ) -> AdminAuthAdapter:
        return AdminAuthAdapter(set_role, set_banned, set_organizer, get_all)


class UseCaseProvider(Provider):
    @provide(scope=Scope.REQUEST)
    def get_pending_requests(self, uow: UnitOfWorkProtocol) -> GetPendingRequestsUseCase:
        return GetPendingRequestsUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_requests_by_account(self, uow: UnitOfWorkProtocol) -> GetRequestsByAccountUseCase:
        return GetRequestsByAccountUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def create_organizer_request(self, uow: UnitOfWorkProtocol) -> CreateOrganizerRequestUseCase:
        return CreateOrganizerRequestUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def approve_organizer_request(
        self,
        uow: UnitOfWorkProtocol,
        account_service: AdminAccountAdapter,
        auth_service: AdminAuthAdapter,
        email_service: EmailServiceProtocol,
    ) -> ApproveOrganizerRequestUseCase:
        return ApproveOrganizerRequestUseCase(
            _uow=uow,
            _account_service=account_service,
            _auth_service=auth_service,
            _email_service=email_service,
        )

    @provide(scope=Scope.REQUEST)
    def reject_organizer_request(
        self, uow: UnitOfWorkProtocol, email_service: EmailServiceProtocol
    ) -> RejectOrganizerRequestUseCase:
        return RejectOrganizerRequestUseCase(_uow=uow, _email_service=email_service)

    @provide(scope=Scope.REQUEST)
    def get_all_accounts(self, account_service: AdminAccountAdapter, auth_service: AdminAuthAdapter) -> GetAllAccountsUseCase:
        return GetAllAccountsUseCase(_account_service=account_service, _auth_service=auth_service)

    @provide(scope=Scope.REQUEST)
    def ban_account(
        self, account_service: AdminAccountAdapter, auth_service: AdminAuthAdapter
    ) -> BanAccountUseCase:
        return BanAccountUseCase(_account_service=account_service, _auth_service=auth_service)

    @provide(scope=Scope.REQUEST)
    def unban_account(
        self, account_service: AdminAccountAdapter, auth_service: AdminAuthAdapter
    ) -> UnbanAccountUseCase:
        return UnbanAccountUseCase(_account_service=account_service, _auth_service=auth_service)

    @provide(scope=Scope.REQUEST)
    def set_role(self, auth_service: AdminAuthAdapter) -> SetRoleUseCase:
        return SetRoleUseCase(_auth_service=auth_service)

    @provide(scope=Scope.REQUEST)
    def get_all_admins(
        self, account_service: AdminAccountAdapter, auth_service: AdminAuthAdapter
    ) -> GetAllAdminsUseCase:
        return GetAllAdminsUseCase(_account_service=account_service, _auth_service=auth_service)


def get_providers() -> list:
    return [UoWProvider(), InfrastructureProvider(), UseCaseProvider()]
