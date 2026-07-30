"""Роутеры finance-service."""

from litestar import Router

from show2go.modules.finance.presentation.api.rest.v1.controllers.finance import FinanceController

api_v1_router = Router(
    path="/api/v1",
    route_handlers=[FinanceController],
)
