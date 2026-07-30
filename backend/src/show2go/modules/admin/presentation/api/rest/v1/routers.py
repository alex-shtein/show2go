"""Роутер admin-service."""

from litestar import Router

from show2go.config.security import admin_guard
from show2go.modules.admin.presentation.api.rest.v1.controllers.accounts import AccountsController
from show2go.modules.admin.presentation.api.rest.v1.controllers.admin_management import AdminManagementController
from show2go.modules.admin.presentation.api.rest.v1.controllers.events import EventsController, PlatformController
from show2go.modules.admin.presentation.api.rest.v1.controllers.organizer_requests import OrganizerRequestsController

router = Router(
    path="/",
    route_handlers=[
        AccountsController,
        AdminManagementController,
        EventsController,
        PlatformController,
        OrganizerRequestsController,
    ],
    # Роль admin/superadmin проверяется поверх глобальной аутентификации (403).
    guards=[admin_guard],
)
