"""DTO заявок организаторов."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal, final
from uuid import UUID


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class OrganizerRequestDTO:
    id: UUID
    account_id: UUID
    brand_name: str
    inn: str
    description: str
    legal_name: str | None
    kpp: str | None
    settlement_account: str | None
    bik: str | None
    bank_name: str | None
    status: str
    organizer_id: UUID | None
    admin_comment: str | None
    account_email: str | None
    account_name: str | None
    reviewed_at: datetime | None
    created_at: datetime
    updated_at: datetime


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class CreateOrganizerRequestDTO:
    account_id: UUID
    brand_name: str
    inn: str
    description: str
    legal_name: str | None = None
    kpp: str | None = None
    settlement_account: str | None = None
    bik: str | None = None
    bank_name: str | None = None
    account_email: str | None = None
    account_name: str | None = None
