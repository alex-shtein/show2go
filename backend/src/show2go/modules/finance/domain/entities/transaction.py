"""Доменная сущность транзакции."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from typing import final
from uuid import UUID

from show2go.modules.finance.domain.exceptions import DomainValidationError

from show2go.modules.finance.domain.value_objects.enums import CurrencyType, DirectionType, TransactionType


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class TransactionEntity:
    """Неизменяемая запись журнала финансовых операций."""

    id: UUID
    account_id: UUID
    type: TransactionType
    amount: Decimal
    currency: CurrencyType
    direction: DirectionType
    description: str
    reference_id: UUID | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        if self.amount <= Decimal(0):
            raise DomainValidationError("Сумма транзакции должна быть больше нуля")
