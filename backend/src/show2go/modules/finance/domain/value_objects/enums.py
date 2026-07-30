"""Value objects — перечисления finance-service."""

from enum import StrEnum


class TransactionType(StrEnum):
    TOPUP = "topup"
    PURCHASE = "purchase"
    CASHBACK = "cashback"
    REFUND = "refund"


class CurrencyType(StrEnum):
    RUB = "rub"
    SHOWCASH = "showcash"


class DirectionType(StrEnum):
    CREDIT = "credit"
    DEBIT = "debit"
