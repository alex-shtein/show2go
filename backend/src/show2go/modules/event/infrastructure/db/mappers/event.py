"""Маппер Event: SQLAlchemy Model ↔ Domain Entity."""

from show2go.modules.event.domain.entities.event import EventEntity
from show2go.modules.event.domain.value_objects.enums import ModerationEventType
from show2go.modules.event.infrastructure.db.models.event import EventModel


class EventMapper:
    @staticmethod
    def to_entity(model: EventModel) -> EventEntity:
        return EventEntity(
            id=model.id,
            organizer_id=model.organizer_id,
            title=model.title,
            description=model.description,
            categories=model.categories or [],
            venue_address=model.venue_address,
            city=model.city,
            starts_at=model.starts_at,
            status=model.status,
            moderation_status=model.moderation_status,
            moderation_type=model.moderation_type if model.moderation_type else ModerationEventType.CREATE,
            poster_urls=model.poster_urls or [],
            age_restriction=model.age_restriction,
            cashback_percent=model.cashback_percent,
            pending_data=model.pending_data,
            created_at=model.created_at,
            reviewed_by=model.reviewed_by,
            reviewed_at=model.reviewed_at,
            rejection_reason=model.rejection_reason,
        )

    @staticmethod
    def to_model(entity: EventEntity) -> EventModel:
        return EventModel(
            id=entity.id,
            organizer_id=entity.organizer_id,
            title=entity.title,
            description=entity.description,
            categories=entity.categories,
            venue_address=entity.venue_address,
            city=entity.city,
            starts_at=entity.starts_at,
            status=entity.status,
            moderation_status=entity.moderation_status,
            moderation_type=entity.moderation_type,
            poster_urls=entity.poster_urls,
            age_restriction=entity.age_restriction,
            cashback_percent=entity.cashback_percent,
            pending_data=entity.pending_data,
            created_at=entity.created_at,
            reviewed_by=entity.reviewed_by,
            reviewed_at=entity.reviewed_at,
            rejection_reason=entity.rejection_reason,
        )
