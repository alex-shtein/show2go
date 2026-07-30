"""Контроллер финансов (история транзакций)."""

import dataclasses

from dishka.integrations.litestar import FromDishka, inject
from litestar import Controller, Request, get
from litestar.status_codes import HTTP_200_OK

from show2go.modules.finance.application.use_cases.finance import GetTransactionsUseCase
from show2go.modules.finance.presentation.api.rest.v1.schemas.responses.finance import (
    TransactionResponse,
)


class FinanceController(Controller):
    """История транзакций пользователя."""

    path = "/wallet"
    tags = ["Finance"]

    @get("/transactions", status_code=HTTP_200_OK)
    @inject
    async def get_transactions(
        self,
        request: Request,
        use_case: FromDishka[GetTransactionsUseCase],
        limit: int = 20,
        offset: int = 0,
    ) -> list[TransactionResponse]:
        """Возвращает историю транзакций пользователя."""
        results = await use_case.execute(
            account_id=request.state.account_id, limit=limit, offset=offset
        )
        return [TransactionResponse(**dataclasses.asdict(r)) for r in results]
