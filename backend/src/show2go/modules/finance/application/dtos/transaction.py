"""DTO транзакции."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import final
from uuid import UUID

from show2go.modules.finance.domain.value_objects.enums import CurrencyType, DirectionType, TransactionType


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class TransactionDTO:
    id: UUID
    account_id: UUID
    type: TransactionType
    amount: Decimal
    currency: CurrencyType
    direction: DirectionType
    description: str
    reference_id: UUID | None
    created_at: datetime


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class CreateTransactionDTO:
    """Команда создания транзакции (от ticket-service через internal API)."""

    account_id: UUID
    type: TransactionType
    amount: Decimal
    currency: CurrencyType
    direction: DirectionType
    description: str
    reference_id: UUID | None = None
