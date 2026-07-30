"""Контроллер настроек платформы (публичные и внутренние)."""

from dishka.integrations.litestar import FromDishka, inject
from litestar import Controller, get
from litestar.status_codes import HTTP_200_OK

from show2go.modules.event.application.use_cases.platform import (
    GetPlatformCashbackUseCase,
    GetPlatformCommissionUseCase,
)


class PlatformController(Controller):
    path = "/settings"
    tags = ["Platform"]

    @get("/cashback", status_code=HTTP_200_OK)
    @inject
    async def get_cashback(
        self,
        use_case: FromDishka[GetPlatformCashbackUseCase],
    ) -> dict:
        """Возвращает текущий процент кэшбека (публичный эндпоинт)."""
        percent = await use_case.execute()
        return {"cashback_percent": percent}

    @get("/commission", status_code=HTTP_200_OK)
    @inject
    async def get_commission(
        self,
        use_case: FromDishka[GetPlatformCommissionUseCase],
    ) -> dict:
        """Возвращает процент комиссии площадки (для формы события у организатора)."""
        percent = await use_case.execute()
        return {"commission_percent": percent}
