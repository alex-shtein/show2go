"""Роутеры event-service."""

from litestar import Router

from show2go.modules.event.presentation.api.rest.v1.controllers.events import EventsController
from show2go.modules.event.presentation.api.rest.v1.controllers.favorites import FavoritesController
from show2go.modules.event.presentation.api.rest.v1.controllers.platform import PlatformController

api_v1_router = Router(
    path="/api/v1",
    route_handlers=[EventsController, FavoritesController, PlatformController],
)
