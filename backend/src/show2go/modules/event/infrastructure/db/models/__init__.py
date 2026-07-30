"""SQLAlchemy registry и вспомогательные типы для event-service."""

from sqlalchemy.orm import registry

from show2go.modules.event.domain.value_objects.enums import EventStatus, ModerationStatus

mapper_registry = registry()

__all__ = ["mapper_registry", "EventStatus", "ModerationStatus"]
