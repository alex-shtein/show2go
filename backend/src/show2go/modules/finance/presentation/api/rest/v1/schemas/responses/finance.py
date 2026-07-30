"""Схемы ответов finance-service."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel

from show2go.modules.finance.domain.value_objects.enums import CurrencyType, DirectionType, TransactionType


class TransactionResponse(BaseModel):
    id: UUID
    account_id: UUID
    type: TransactionType
    amount: Decimal
    currency: CurrencyType
    direction: DirectionType
    description: str
    reference_id: UUID | None
    created_at: datetime
