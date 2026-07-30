"""Контроллер управления ролями (только суперадмин)."""

from uuid import UUID

from dishka.integrations.litestar import FromDishka, inject
from litestar import Controller, post
from litestar.exceptions import PermissionDeniedException
from litestar.connection import Request

from show2go.modules.admin.application.use_cases.admin_management import SetRoleUseCase
from show2go.modules.admin.presentation.api.rest.v1.schemas.requests.admin import SetRoleRequest


class AdminManagementController(Controller):
    path = "/api/v1/admin/accounts"

    @post("/{account_id:uuid}/set-role")
    @inject
    async def set_role(
        self,
        account_id: UUID,
        request: Request,
        data: SetRoleRequest,
        use_case: FromDishka[SetRoleUseCase],
    ) -> dict:
        if request.state.get("role") != "superadmin":
            raise PermissionDeniedException("Только суперадмин может назначать роли")
        await use_case.execute(account_id, data.role)
        return {"success": True}
