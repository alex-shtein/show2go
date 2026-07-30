"""Dishka-провайдеры зависимостей account-service."""

from pathlib import Path

import httpx
from dishka import Provider, Scope, provide
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from show2go.modules.account.application.interfaces.storage import StorageProtocol
from show2go.modules.account.application.interfaces.uow import UoWProtocol
from show2go.modules.account.application.use_cases.organizer import (
    CreateOrganizerRequestUseCase,
    GetMyOrganizerRequestsUseCase,
    GetMyOrganizerUseCase,
    GetOrganizerPublicUseCase,
    UpdateOrganizerUseCase,
)
from show2go.modules.account.application.use_cases.profile import (
    ActivateOrganizerUseCase,
    BanAccountUseCase,
    CreateProfileUseCase,
    CreditBalanceUseCase,
    DeductBalanceUseCase,
    GetAllProfilesUseCase,
    GetMeUseCase,
    GetProfileByIdUseCase,
    GetProfilesByIdsUseCase,
    UnbanAccountUseCase,
    UpdateMeUseCase,
    UploadAvatarUseCase,
)
from show2go.config.settings import Settings
from show2go.modules.account.infrastructure.db.uow import SqlAlchemyUoW
from show2go.modules.account.infrastructure.adapters.admin_adapter import AccountAdminAdapter
from show2go.modules.admin.application.use_cases.organizer_request import (
    CreateOrganizerRequestUseCase as AdminCreateOrgReqUC,
    GetRequestsByAccountUseCase as AdminGetReqByAccountUC,
)
from show2go.modules.account.infrastructure.storage.local import LocalStorage


class UoWProvider(Provider):
    """UoW модуля поверх центральной request-сессии."""

    @provide(scope=Scope.REQUEST)
    def get_uow(self, session: AsyncSession) -> UoWProtocol:
        return SqlAlchemyUoW(_session=session)


class InfrastructureProvider(Provider):
    """Провайдер инфраструктурных зависимостей."""

    @provide(scope=Scope.REQUEST)
    def get_admin_client(
        self, create_req: AdminCreateOrgReqUC, get_by_account: AdminGetReqByAccountUC
    ) -> AccountAdminAdapter:
        return AccountAdminAdapter(create_req, get_by_account)

    @provide(scope=Scope.APP)
    def get_storage(self, settings: Settings) -> StorageProtocol:
        return LocalStorage(
            _media_root=Path(settings.media_root),
            _base_url=settings.media_base_url,
        )


class UseCaseProvider(Provider):
    """Провайдер use cases."""

    @provide(scope=Scope.REQUEST)
    def get_create_profile(self, uow: UoWProtocol) -> CreateProfileUseCase:
        return CreateProfileUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_get_me(self, uow: UoWProtocol) -> GetMeUseCase:
        return GetMeUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_profile_by_id(self, uow: UoWProtocol) -> GetProfileByIdUseCase:
        return GetProfileByIdUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_all_profiles(self, uow: UoWProtocol) -> GetAllProfilesUseCase:
        return GetAllProfilesUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_profiles_by_ids(self, uow: UoWProtocol) -> GetProfilesByIdsUseCase:
        return GetProfilesByIdsUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_update_me(self, uow: UoWProtocol) -> UpdateMeUseCase:
        return UpdateMeUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_upload_avatar(
        self, uow: UoWProtocol, storage: StorageProtocol
    ) -> UploadAvatarUseCase:
        return UploadAvatarUseCase(_uow=uow, _storage=storage)

    @provide(scope=Scope.REQUEST)
    def get_ban(self, uow: UoWProtocol) -> BanAccountUseCase:
        return BanAccountUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_unban(self, uow: UoWProtocol) -> UnbanAccountUseCase:
        return UnbanAccountUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_activate_organizer(self, uow: UoWProtocol) -> ActivateOrganizerUseCase:
        return ActivateOrganizerUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_deduct_balance(self, uow: UoWProtocol) -> DeductBalanceUseCase:
        return DeductBalanceUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_credit_balance(self, uow: UoWProtocol) -> CreditBalanceUseCase:
        return CreditBalanceUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_organizer_public(self, uow: UoWProtocol) -> GetOrganizerPublicUseCase:
        return GetOrganizerPublicUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_my_organizer(self, uow: UoWProtocol) -> GetMyOrganizerUseCase:
        return GetMyOrganizerUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_update_organizer(self, uow: UoWProtocol) -> UpdateOrganizerUseCase:
        return UpdateOrganizerUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def get_my_organizer_requests(
        self, admin_service: AccountAdminAdapter
    ) -> GetMyOrganizerRequestsUseCase:
        return GetMyOrganizerRequestsUseCase(_admin_service=admin_service)

    @provide(scope=Scope.REQUEST)
    def get_create_organizer_request(
        self, admin_service: AccountAdminAdapter, uow: UoWProtocol
    ) -> CreateOrganizerRequestUseCase:
        return CreateOrganizerRequestUseCase(_admin_service=admin_service, _uow=uow)


def get_providers() -> list:
    """Возвращает провайдеры модуля (без Settings/DB — они центральные)."""
    return [UoWProvider(), InfrastructureProvider(), UseCaseProvider()]
