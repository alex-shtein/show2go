"""Контроллер управления аккаунтами."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Controller, get, post
from litestar.connection import Request

from show2go.modules.admin.application.use_cases.admin_management import (
    BanAccountUseCase,
    GetAllAccountsUseCase,
    GetAllAdminsUseCase,
    SetRoleUseCase,
    UnbanAccountUseCase,
)
from show2go.modules.admin.presentation.api.rest.v1.schemas.responses.account import AccountResponse


def _info_to_response(info) -> AccountResponse:
    return AccountResponse(
        id=info.id,
        email=info.email,
        username=info.username,
        first_name=info.first_name,
        last_name=info.last_name,
        is_organizer=info.is_organizer,
        is_banned=info.is_banned,
        showcash_balance=info.showcash_balance,
        created_at=info.created_at,
        role=info.role,
    )


class AccountsController(Controller):
    path = "/api/v1/admin/accounts"

    @get("/")
    @inject
    async def get_all(
        self,
        request: Request,
        use_case: FromDishka[GetAllAccountsUseCase],
        limit: int = 20,
        offset: int = 0,
        search: str | None = None,
    ) -> list[AccountResponse]:
        infos = await use_case.execute(limit=limit, offset=offset, search=search)
        return [_info_to_response(i) for i in infos]

    @get("/admins")
    @inject
    async def get_admins(
        self,
        request: Request,
        use_case: FromDishka[GetAllAdminsUseCase],
    ) -> list[AccountResponse]:
        infos = await use_case.execute()
        return [_info_to_response(i) for i in infos]

    @post("/{account_id:uuid}/ban")
    @inject
    async def ban(
        self,
        account_id: UUID,
        request: Request,
        use_case: FromDishka[BanAccountUseCase],
    ) -> dict:
        await use_case.execute(account_id)
        return {"success": True}

    @post("/{account_id:uuid}/unban")
    @inject
    async def unban(
        self,
        account_id: UUID,
        request: Request,
        use_case: FromDishka[UnbanAccountUseCase],
    ) -> dict:
        await use_case.execute(account_id)
        return {"success": True}

    @post("/{account_id:uuid}/set-role")
    @inject
    async def set_role(
        self,
        account_id: UUID,
        request: Request,
        use_case: FromDishka[SetRoleUseCase],
    ) -> dict:
        body = await request.json()
        await use_case.execute(account_id=account_id, role=str(body.get("role", "user")))
        return {"success": True}
