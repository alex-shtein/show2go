"""Value objects — перечисления account-service."""

from enum import StrEnum


class OrgReqStatus(StrEnum):
    """Статус заявки на роль организатора."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class Gender(StrEnum):
    """Пол пользователя."""

    M = "m"
    W = "w"
