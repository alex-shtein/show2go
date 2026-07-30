"""Схемы internal-запросов finance-service."""

from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from show2go.modules.finance.domain.value_objects.enums import CurrencyType, DirectionType, TransactionType


class CreateTransactionBody(BaseModel):
    """Тело запроса на создание транзакции (от ticket-service)."""

    account_id: UUID
    type: TransactionType
    amount: Decimal = Field(..., gt=0)
    currency: CurrencyType
    direction: DirectionType
    description: str
    reference_id: UUID | None = None
