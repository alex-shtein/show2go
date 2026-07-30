"""Маппер заявки на возврат билета."""

from show2go.modules.ticket.domain.entities.refund_request import RefundRequestEntity
from show2go.modules.ticket.infrastructure.db.models.refund_request import RefundRequestModel


class RefundRequestMapper:
    @staticmethod
    def to_entity(model: RefundRequestModel) -> RefundRequestEntity:
        return RefundRequestEntity(
            id=model.id,
            ticket_id=model.ticket_id,
            account_id=model.account_id,
            amount_rub=model.amount_rub,
            reason=model.reason,
            status=model.status,  # type: ignore[arg-type]
            admin_comment=model.admin_comment,
            event_title=model.event_title,
            buyer_email=model.buyer_email,
            resolved_at=model.resolved_at,
            created_at=model.created_at,
        )

    @staticmethod
    def to_model(entity: RefundRequestEntity) -> RefundRequestModel:
        return RefundRequestModel(
            id=entity.id,
            ticket_id=entity.ticket_id,
            account_id=entity.account_id,
            amount_rub=entity.amount_rub,
            reason=entity.reason,
            status=entity.status,
            admin_comment=entity.admin_comment,
            event_title=entity.event_title,
            buyer_email=entity.buyer_email,
            resolved_at=entity.resolved_at,
            created_at=entity.created_at,
        )
