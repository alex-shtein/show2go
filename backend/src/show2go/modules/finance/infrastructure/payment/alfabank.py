"""Платёжный шлюз Альфа-Банка (RBS/ECOM REST API).

Тест: https://alfa.rbsuat.com/payment/rest (самоподписанный сертификат —
verify_ssl=False), бой: https://payment.alfabank.ru/payment/rest.

Особенности API:
- суммы в КОПЕЙКАХ (int);
- наш externalId (UUID заказа) передаётся как orderNumber — связка для поиска
  платежа в ЛК банка (возвраты, сверка);
- registerPreAuth.do — двухстадийная оплата: холд, затем deposit.do (списание)
  или reverse.do (отмена холда);
- ответы 200 OK даже при ошибке — признак ошибки errorCode != "0"
  (у register отсутствие errorCode = успех);
- orderStatus в getOrderStatusExtended.do: 0 — зарегистрирован, 1 — захолдирован,
  2 — списан, 3 — отменён (reverse), 4 — возвращён (refund), 6 — отклонён.

Фискализация (54-ФЗ): корзина orderBundle передаётся ТОЛЬКО в registerPreAuth.do
(в deposit.do и refund.do при полном возврате не нужна — подтверждено банком).
Чек касса (CloudKassir) пробивает на deposit.do и сама шлёт его покупателю на
email из orderBundle.customerDetails. Статика (ИНН S2G, СНО, признак агента) —
в кабинете Альфы; динамика (наименование, сумма, email, реквизиты организатора)
— здесь.
"""

import json
import os
import ssl
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, final
from uuid import UUID

import certifi
import httpx
import structlog

from show2go.modules.finance.application.interfaces.payment import (
    FiscalReceiptDTO,
    PaymentInitResult,
    PaymentStatusResult,
)
from show2go.modules.finance.infrastructure.exceptions import PaymentGatewayError

logger = structlog.get_logger(__name__)

_ORDER_STATUS_HELD = 1
_ORDER_STATUS_DEPOSITED = 2
_FAILED_STATUSES = {3, 4, 6}

# Фискальные константы (согласованы с заказчиком и настройками кабинета Альфы).
_TAX_SYSTEM_USN_INCOME = 1   # тег 1055 — УСН «доходы»
_TAX_TYPE_NO_VAT = 0         # тег 1199 — без НДС
_PAYMENT_METHOD_FULL_PREPAY = "1"  # тег 1214 — предоплата 100%
_PAYMENT_OBJECT_SERVICE = "4"      # тег 1212 — услуга
_AGENT_TYPE_AGENT = "7"            # тег 1057 — агент (ФФД: 5 поверенный, 6 комиссионер, 7 агент)
_CURRENCY_RUB = 643


def _kopecks(amount: Decimal) -> int:
    return int((amount * 100).quantize(Decimal("1")))


def _order_bundle(receipt: FiscalReceiptDTO, order_id: UUID) -> str:
    """Корзина из одной позиции (один билет) для фискализации."""
    amount = _kopecks(receipt.amount)
    return json.dumps(
        {
            "customerDetails": {"email": receipt.customer_email},
            # taxSystem на уровне orderBundle банк не принимает (проверено на бою:
            # «Unrecognized field taxSystem») — СНО берётся из настроек кабинета.
            "cartItems": {
                "items": [
                    {
                        "positionId": "1",
                        "name": receipt.item_name,
                        "quantity": {"value": 1, "measure": "шт"},
                        "itemCode": str(order_id),
                        "itemPrice": amount,
                        "itemAmount": amount,
                        "itemCurrency": _CURRENCY_RUB,
                        "tax": {"taxType": _TAX_TYPE_NO_VAT},
                        "itemAttributes": {
                            "attributes": [
                                {"name": "paymentMethod", "value": _PAYMENT_METHOD_FULL_PREPAY},
                                {"name": "paymentObject", "value": _PAYMENT_OBJECT_SERVICE},
                                {"name": "agent_info.type", "value": _AGENT_TYPE_AGENT},
                                {"name": "supplier_info.name", "value": receipt.supplier_name},
                                {"name": "supplier_info.inn", "value": receipt.supplier_inn},
                            ]
                        },
                    }
                ]
            },
        },
        ensure_ascii=False,
    )


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class AlfabankGateway:
    _http_client: httpx.AsyncClient
    _username: str
    _password: str
    _base_url: str
    _return_url: str

    async def _call(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        # Только логин+пароль: токен («Открытый ключ») банк принимает лишь для
        # registerPreAuth/getOrderStatus, а deposit/reverse/refund требуют пару
        # userName+password (проверено на бою 28.07.2026).
        payload = {"userName": self._username, "password": self._password, **params}
        response = await self._http_client.post(f"{self._base_url}/{method}", data=payload)
        response.raise_for_status()
        data = response.json()
        error_code = str(data.get("errorCode", "0"))
        if error_code != "0":
            logger.error(
                "alfabank_api_error",
                method=method,
                error_code=error_code,
                error_message=data.get("errorMessage", ""),
            )
            raise PaymentGatewayError(f"Альфа-Банк {method}: {data.get('errorMessage', f'код {error_code}')}")
        return data

    async def create_payment(
        self, amount: Decimal, order_id: UUID, receipt: FiscalReceiptDTO
    ) -> PaymentInitResult:
        data = await self._call(
            "registerPreAuth.do",
            {
                "orderNumber": str(order_id),
                "amount": _kopecks(amount),
                "currency": _CURRENCY_RUB,  # обязателен: иначе валюта заказа не сойдётся с корзиной
                "returnUrl": f"{self._return_url}?order_id={order_id}",
                "description": f"Билет show2go, заказ {order_id}",
                "email": receipt.customer_email,
                "orderBundle": _order_bundle(receipt, order_id),
            },
        )
        logger.info("alfabank_payment_registered", order_id=str(order_id), bank_order_id=data["orderId"])
        return PaymentInitResult(gateway_payment_id=data["orderId"], payment_url=data["formUrl"])

    async def get_payment_status(self, gateway_payment_id: str) -> PaymentStatusResult:
        data = await self._call("getOrderStatusExtended.do", {"orderId": gateway_payment_id})
        status = int(data.get("orderStatus", 0))
        return PaymentStatusResult(
            gateway_payment_id=gateway_payment_id,
            is_held=status == _ORDER_STATUS_HELD,
            is_completed=status == _ORDER_STATUS_DEPOSITED,
            is_failed=status in _FAILED_STATUSES,
        )

    async def deposit(self, gateway_payment_id: str, amount: Decimal) -> None:
        await self._call("deposit.do", {"orderId": gateway_payment_id, "amount": _kopecks(amount)})
        logger.info("alfabank_deposited", bank_order_id=gateway_payment_id, amount=str(amount))

    async def reverse(self, gateway_payment_id: str) -> None:
        await self._call("reverse.do", {"orderId": gateway_payment_id})
        logger.info("alfabank_reversed", bank_order_id=gateway_payment_id)

    async def refund(self, gateway_payment_id: str, amount: Decimal) -> None:
        await self._call("refund.do", {"orderId": gateway_payment_id, "amount": _kopecks(amount)})
        logger.info("alfabank_refunded", bank_order_id=gateway_payment_id, amount=str(amount))


def build_alfabank_http_client(verify_ssl: bool, ca_bundle: str = "") -> httpx.AsyncClient:
    """Отдельный httpx-клиент.

    verify_ssl=False — тестовый стенд с самоподписанным сертификатом.
    ca_bundle — доп. корни поверх публичных (certifi): домены Альфы мигрируют на
    сертификаты, подписанные корнем Минцифры (Russian Trusted Root/Sub CA), которого
    нет в стандартном наборе. Бандл добавляется к certifi, а не заменяет его, — так
    валидируются и старый TrustAsia-серт, и новый Минцифры.
    """
    if not verify_ssl:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        return httpx.AsyncClient(timeout=20.0, verify=ctx)

    ctx = ssl.create_default_context(cafile=certifi.where())
    if ca_bundle and os.path.exists(ca_bundle):
        ctx.load_verify_locations(cafile=ca_bundle)
        logger.info("alfabank_ca_bundle_loaded", path=ca_bundle)
    return httpx.AsyncClient(timeout=20.0, verify=ctx)
