"""Маппер PaymentOrderEntity ↔ PaymentOrderModel."""

from show2go.modules.finance.domain.entities.payment_order import PaymentOrderEntity
from show2go.modules.finance.infrastructure.db.models.payment_order import PaymentOrderModel


class PaymentOrderMapper:
    @staticmethod
    def to_entity(model: PaymentOrderModel) -> PaymentOrderEntity:
        return PaymentOrderEntity(
            id=model.id,
            account_id=model.account_id,
            event_id=model.event_id,
            tier_id=model.tier_id,
            amount_rub=model.amount_rub,
            showcash_applied=model.showcash_applied,
            event_title=model.event_title,
            tier_name=model.tier_name,
            cashback_percent=model.cashback_percent,
            status=model.status,
            bank_order_id=model.bank_order_id,
            ticket_id=model.ticket_id,
            expires_at=model.expires_at,
            event_starts_at=model.event_starts_at,
            cashback_credited_at=model.cashback_credited_at,
            created_at=model.created_at,
        )

    @staticmethod
    def to_model(entity: PaymentOrderEntity) -> PaymentOrderModel:
        return PaymentOrderModel(
            id=entity.id,
            account_id=entity.account_id,
            event_id=entity.event_id,
            tier_id=entity.tier_id,
            amount_rub=entity.amount_rub,
            showcash_applied=entity.showcash_applied,
            event_title=entity.event_title,
            tier_name=entity.tier_name,
            cashback_percent=entity.cashback_percent,
            status=entity.status,
            bank_order_id=entity.bank_order_id,
            ticket_id=entity.ticket_id,
            expires_at=entity.expires_at,
            event_starts_at=entity.event_starts_at,
            cashback_credited_at=entity.cashback_credited_at,
            created_at=entity.created_at,
        )

    @staticmethod
    def update_model(model: PaymentOrderModel, entity: PaymentOrderEntity) -> None:
        model.status = entity.status
        model.bank_order_id = entity.bank_order_id
        model.ticket_id = entity.ticket_id
        model.cashback_credited_at = entity.cashback_credited_at
