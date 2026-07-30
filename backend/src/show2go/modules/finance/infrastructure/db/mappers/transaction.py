"""Маппер Transaction: SQLAlchemy Model ↔ Domain Entity."""

from show2go.modules.finance.domain.entities.transaction import TransactionEntity
from show2go.modules.finance.infrastructure.db.models.transaction import TransactionModel


class TransactionMapper:
    @staticmethod
    def to_entity(model: TransactionModel) -> TransactionEntity:
        return TransactionEntity(
            id=model.id,
            account_id=model.account_id,
            type=model.type,
            amount=model.amount,
            currency=model.currency,
            direction=model.direction,
            description=model.description,
            reference_id=model.reference_id,
            created_at=model.created_at,
        )

    @staticmethod
    def to_model(entity: TransactionEntity) -> TransactionModel:
        m = TransactionModel()
        m.id = entity.id
        m.account_id = entity.account_id
        m.type = entity.type
        m.amount = entity.amount
        m.currency = entity.currency
        m.direction = entity.direction
        m.description = entity.description
        m.reference_id = entity.reference_id
        m.created_at = entity.created_at
        return m
