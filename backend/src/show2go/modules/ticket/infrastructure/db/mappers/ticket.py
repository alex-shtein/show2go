"""Маппер билета."""

from show2go.modules.ticket.domain.entities.ticket import TicketEntity
from show2go.modules.ticket.infrastructure.db.models.ticket import TicketModel


class TicketMapper:
    @staticmethod
    def to_entity(model: TicketModel) -> TicketEntity:
        return TicketEntity(
            id=model.id,
            event_id=model.event_id,
            account_id=model.account_id,
            qr_token=model.qr_token,
            price_paid=float(model.price_paid),
            currency=model.currency,  # type: ignore[arg-type]
            buyer_first_name=model.buyer_first_name,
            buyer_last_name=model.buyer_last_name,
            buyer_email=model.buyer_email,
            buyer_username=model.buyer_username,
            scanned_by=model.scanned_by,
            is_used=model.is_used,
            used_at=model.used_at,
            is_refunded=model.is_refunded,
            refunded_at=model.refunded_at,
            created_at=model.created_at,
            tier_id=model.tier_id,
            tier_name=model.tier_name,
        )

    @staticmethod
    def to_model(entity: TicketEntity) -> TicketModel:
        model = TicketModel(
            id=entity.id,
            event_id=entity.event_id,
            account_id=entity.account_id,
            qr_token=entity.qr_token,
            price_paid=entity.price_paid,
            currency=entity.currency,
            buyer_first_name=entity.buyer_first_name,
            buyer_last_name=entity.buyer_last_name,
            buyer_email=entity.buyer_email,
            buyer_username=entity.buyer_username,
            scanned_by=entity.scanned_by,
            is_used=entity.is_used,
            used_at=entity.used_at,
            is_refunded=entity.is_refunded,
            refunded_at=entity.refunded_at,
            created_at=entity.created_at,
            tier_id=entity.tier_id,
            tier_name=entity.tier_name,
        )
        return model
