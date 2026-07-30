"""Сборка роутера API v1 auth-service."""

from litestar import Router

from show2go.modules.auth.presentation.api.rest.v1.controllers.auth import AuthController
from show2go.modules.auth.presentation.api.rest.v1.controllers.verify import VerifyController

api_v1_router = Router(
    path="/api/v1",
    route_handlers=[
        AuthController,
        VerifyController,
    ],
)
