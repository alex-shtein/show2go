"""Репозиторий транзакций — SQLAlchemy."""

from dataclasses import dataclass
from typing import final
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from show2go.modules.finance.domain.entities.transaction import TransactionEntity
from show2go.modules.finance.infrastructure.db.mappers.transaction import TransactionMapper
from show2go.modules.finance.infrastructure.db.models.transaction import TransactionModel


@final
@dataclass(slots=True, kw_only=True)
class PostgresTransactionRepository:
    _session: AsyncSession

    async def get_by_account(
        self, account_id: UUID, limit: int = 20, offset: int = 0
    ) -> list[TransactionEntity]:
        result = await self._session.execute(
            select(TransactionModel)
            .where(TransactionModel.account_id == account_id)
            .order_by(TransactionModel.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return [TransactionMapper.to_entity(m) for m in result.scalars().all()]

    async def save(self, transaction: TransactionEntity) -> None:
        self._session.add(TransactionMapper.to_model(transaction))

