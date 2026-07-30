"""Роутер ticket-service."""

from litestar import Router

from show2go.modules.ticket.presentation.api.rest.v1.controllers.payment_webhooks import PaymentWebhooksController
from show2go.modules.ticket.presentation.api.rest.v1.controllers.payouts_admin import PayoutsAdminController
from show2go.modules.ticket.presentation.api.rest.v1.controllers.refund_admin import RefundAdminController
from show2go.modules.ticket.presentation.api.rest.v1.controllers.scanner import OrganizerScannerController, PublicScannerController
from show2go.modules.ticket.presentation.api.rest.v1.controllers.tickets import TicketsController

router = Router(
    path="/",
    route_handlers=[
        TicketsController,
        OrganizerScannerController,
        PublicScannerController,
        PaymentWebhooksController,
        RefundAdminController,
        PayoutsAdminController,
    ],
)
