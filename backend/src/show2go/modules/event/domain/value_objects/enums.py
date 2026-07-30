"""Перечисления домена event-service."""

from enum import StrEnum


class EventStatus(StrEnum):
    DRAFT = "draft"
    PUBLISHED = "published"
    CANCELED = "canceled"
    PASSED = "passed"


class ModerationStatus(StrEnum):
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"


class ModerationEventType(StrEnum):
    CREATE = "create"
    UPDATE = "update"
