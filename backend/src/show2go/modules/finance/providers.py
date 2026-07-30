"""Dishka-провайдеры finance-service."""

import httpx
from dishka import Provider, Scope, provide
from sqlalchemy.ext.asyncio import AsyncSession

from show2go.modules.finance.application.interfaces.payment import PaymentGatewayProtocol
from show2go.modules.finance.application.interfaces.uow import UoWProtocol
from show2go.modules.finance.application.use_cases.finance import (
    CreateTransactionUseCase,
    GetTransactionsUseCase,
)
from show2go.config.settings import Settings
from show2go.modules.finance.infrastructure.db.uow import SqlAlchemyUoW
from show2go.modules.finance.infrastructure.payment.alfabank import AlfabankGateway, build_alfabank_http_client
from show2go.modules.finance.infrastructure.payment.stub import StubPaymentGateway


class UoWProvider(Provider):
    @provide(scope=Scope.REQUEST)
    def get_uow(self, session: AsyncSession) -> UoWProtocol:
        return SqlAlchemyUoW(_session=session)


class InfrastructureProvider(Provider):
    @provide(scope=Scope.APP)
    def get_http_client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(timeout=10.0)

    @provide(scope=Scope.APP)
    def get_payment_gateway(self, settings: Settings) -> PaymentGatewayProtocol:
        if settings.payment_gateway == "alfabank":
            return AlfabankGateway(
                _http_client=build_alfabank_http_client(
                    settings.alfabank_verify_ssl, settings.alfabank_ca_bundle
                ),
                _username=settings.alfabank_username,
                _password=settings.alfabank_password,
                _base_url=settings.alfabank_base_url,
                _return_url=settings.payment_return_url,
            )
        return StubPaymentGateway(_base_url=settings.stub_base_url)


class UseCaseProvider(Provider):
    @provide(scope=Scope.REQUEST)
    def get_transactions(self, uow: UoWProtocol) -> GetTransactionsUseCase:
        return GetTransactionsUseCase(_uow=uow)

    @provide(scope=Scope.REQUEST)
    def create_transaction(self, uow: UoWProtocol) -> CreateTransactionUseCase:
        return CreateTransactionUseCase(_uow=uow)


def get_providers() -> list:
    return [UoWProvider(), InfrastructureProvider(), UseCaseProvider()]
