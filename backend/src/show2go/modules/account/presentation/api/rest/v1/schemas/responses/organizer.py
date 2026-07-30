"""Схемы ответов организатора."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from show2go.modules.account.domain.value_objects.enums import OrgReqStatus


class OrganizerResponse(BaseModel):
    """Данные профиля организатора в ответе API."""

    id: UUID
    account_id: UUID
    brand_name: str
    inn: str | None
    description: str | None
    logo_url: str | None
    website_url: str | None
    is_verified: bool
    created_at: datetime
    updated_at: datetime


class PublicOrganizerResponse(BaseModel):
    """Публичные данные организатора в ответе API."""

    id: UUID
    account_id: UUID
    brand_name: str
    inn: str | None
    description: str | None
    logo_url: str | None
    avatar_url: str | None
    website_url: str | None
    is_verified: bool
    username: str | None
    first_name: str | None
    last_name: str | None
    bio: str | None
    location: str | None
    created_at: datetime


class OrganizerRequestResponse(BaseModel):
    """Данные заявки на статус организатора в ответе API."""

    id: UUID
    account_id: UUID
    status: OrgReqStatus
    brand_name: str
    inn: str | None
    comment: str | None
    admin_comment: str | None
    created_at: datetime
    updated_at: datetime
    # Реквизиты для выплат (этап В)
    legal_name: str | None = None
    kpp: str | None = None
    settlement_account: str | None = None
    bik: str | None = None
    bank_name: str | None = None
