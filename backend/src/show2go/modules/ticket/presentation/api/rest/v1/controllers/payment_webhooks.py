"""Webhook эквайринга: банк уведомляет об изменении статуса заказа.

Альфа-Банк (RBS) шлёт GET/POST с параметрами mdOrder (orderId банка) и
orderNumber (наш externalId). Параметрам не доверяем — FinalizePurchaseUseCase
сам перепроверяет статус запросом к банку. Идемпотентен: повторные уведомления
по завершённому заказу безвредны.
"""

from uuid import UUID

import structlog
from dishka.integrations.litestar import FromDishka, inject
from litestar import Controller, get, post
from litestar.status_codes import HTTP_200_OK

from show2go.modules.ticket.application.use_cases.ticket import FinalizePurchaseUseCase
from show2go.modules.ticket.application.exceptions import NotFoundError

logger = structlog.get_logger(__name__)


class PaymentWebhooksController(Controller):
    path = "/api/v1/webhooks"
    tags = ["Webhooks"]

    async def _handle(self, order_number: str | None, use_case: FinalizePurchaseUseCase) -> dict:
        if not order_number:
            return {"status": "ignored"}
        try:
            order_id = UUID(order_number)
        except ValueError:
            logger.warning("alfabank_webhook_bad_order_number", order_number=order_number)
            return {"status": "ignored"}
        try:
            result = await use_case.execute(order_id)
        except NotFoundError:
            logger.warning("alfabank_webhook_unknown_order", order_id=order_number)
            return {"status": "ignored"}
        logger.info("alfabank_webhook_processed", order_id=order_number, result=result.status)
        return {"status": "ok"}

    @get("/alfabank", status_code=HTTP_200_OK)
    @inject
    async def alfabank_get(
        self,
        use_case: FromDishka[FinalizePurchaseUseCase],
        orderNumber: str | None = None,
    ) -> dict:
        return await self._handle(orderNumber, use_case)

    @post("/alfabank", status_code=HTTP_200_OK)
    @inject
    async def alfabank_post(
        self,
        use_case: FromDishka[FinalizePurchaseUseCase],
        orderNumber: str | None = None,
    ) -> dict:
        return await self._handle(orderNumber, use_case)
