"""Расчёт отчёта агента: выручка по невозвращённым, комиссия 7% (этап В)."""

from decimal import Decimal
from uuid import uuid4

from show2go.modules.ticket.application.use_cases.agent_report import _money, _totals

COMMISSION_PERCENT = Decimal("7")  # дефолт платформы; в use case берётся из настроек


def _row(price, sold, refunded):
    return {"tier_id": uuid4(), "tier_name": "Тариф", "price": Decimal(price), "sold": sold, "refunded": refunded}


def test_revenue_counts_only_non_refunded() -> None:
    # 2 тарифа: 60×1000 (5 возвратов не в счёт) и 30×2000 (3 возврата)
    lines, gross, sold, refunded = _totals([_row("1000", 60, 5), _row("2000", 30, 3)])

    assert gross == Decimal("120000.00")   # 60*1000 + 30*2000
    assert sold == 90
    assert refunded == 8
    assert lines[0].subtotal == Decimal("60000.00")


def test_payout_after_commission() -> None:
    _, gross, _, _ = _totals([_row("1000", 1, 0)])
    commission = _money(gross * COMMISSION_PERCENT / Decimal(100))
    assert commission == Decimal("70.00")
    assert gross - commission == Decimal("930.00")   # пример заказчика


def test_fully_refunded_tier_gives_zero_revenue() -> None:
    _, gross, sold, refunded = _totals([_row("1500", 0, 4)])
    assert gross == Decimal("0")
    assert sold == 0
    assert refunded == 4


def test_empty_event_zero() -> None:
    lines, gross, sold, refunded = _totals([])
    assert lines == [] and gross == Decimal("0") and sold == 0 and refunded == 0
