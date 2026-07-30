"""Маппер TicketTier: SQLAlchemy Model ↔ Domain Entity."""

from show2go.modules.event.domain.entities.ticket_tier import TicketTierEntity
from show2go.modules.event.infrastructure.db.models.ticket_tier import TicketTierModel


class TicketTierMapper:
    @staticmethod
    def to_entity(model: TicketTierModel) -> TicketTierEntity:
        return TicketTierEntity(
            id=model.id,
            event_id=model.event_id,
            name=model.name,
            description=model.description,
            price=model.price,
            total=model.total,
            left=model.left,
            is_open=model.is_open,
            created_at=model.created_at,
        )

    @staticmethod
    def to_model(entity: TicketTierEntity) -> TicketTierModel:
        return TicketTierModel(
            id=entity.id,
            event_id=entity.event_id,
            name=entity.name,
            description=entity.description,
            price=entity.price,
            total=entity.total,
            left=entity.left,
            is_open=entity.is_open,
            created_at=entity.created_at,
        )
