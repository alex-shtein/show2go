"""Use cases finance-service."""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import final
from uuid import UUID, uuid4

import structlog

from show2go.modules.finance.application.dtos.transaction import CreateTransactionDTO, TransactionDTO
from show2go.modules.finance.application.interfaces.uow import UoWProtocol
from show2go.modules.finance.domain.entities.transaction import TransactionEntity

logger = structlog.get_logger(__name__)


def _tx_to_dto(e: TransactionEntity) -> TransactionDTO:
    return TransactionDTO(
        id=e.id,
        account_id=e.account_id,
        type=e.type,
        amount=e.amount,
        currency=e.currency,
        direction=e.direction,
        description=e.description,
        reference_id=e.reference_id,
        created_at=e.created_at,
    )


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class GetTransactionsUseCase:
    """Возвращает историю транзакций пользователя."""

    _uow: UoWProtocol

    async def execute(
        self, account_id: UUID, limit: int = 20, offset: int = 0
    ) -> list[TransactionDTO]:
        async with self._uow as uow:
            txs = await uow.transactions.get_by_account(account_id, limit=limit, offset=offset)
        return [_tx_to_dto(t) for t in txs]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class CreateTransactionUseCase:
    """Создаёт транзакцию (вызывается ticket-service через internal API)."""

    _uow: UoWProtocol

    async def execute(self, dto: CreateTransactionDTO) -> TransactionDTO:
        tx = TransactionEntity(
            id=uuid4(),
            account_id=dto.account_id,
            type=dto.type,
            amount=dto.amount,
            currency=dto.currency,
            direction=dto.direction,
            description=dto.description,
            reference_id=dto.reference_id,
            created_at=datetime.now(UTC),
        )
        async with self._uow as uow:
            await uow.transactions.save(tx)
            await uow.commit()
        logger.info("transaction_created", tx_id=str(tx.id), account_id=str(dto.account_id))
        return _tx_to_dto(tx)
