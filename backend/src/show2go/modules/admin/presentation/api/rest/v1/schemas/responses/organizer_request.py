"""Ответы для заявок организаторов."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class OrganizerRequestResponse(BaseModel):
    id: UUID
    account_id: UUID
    brand_name: str
    inn: str
    description: str
    # Реквизиты для выплаты — админ видит их в карточке заявки
    legal_name: Optional[str] = None
    kpp: Optional[str] = None
    settlement_account: Optional[str] = None
    bik: Optional[str] = None
    bank_name: Optional[str] = None
    status: str
    organizer_id: Optional[UUID]
    admin_comment: Optional[str]
    account_email: Optional[str]
    account_name: Optional[str]
    reviewed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
