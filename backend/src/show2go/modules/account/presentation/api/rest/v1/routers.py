"""Роутеры account-service."""

from litestar import Router

from show2go.modules.account.presentation.api.rest.v1.controllers.accounts import AccountsController
from show2go.modules.account.presentation.api.rest.v1.controllers.organizer import OrganizerController

api_v1_router = Router(
    path="/api/v1",
    route_handlers=[AccountsController, OrganizerController],
)
