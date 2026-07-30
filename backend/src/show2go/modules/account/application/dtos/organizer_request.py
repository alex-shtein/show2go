"""DTO заявки на статус организатора."""

from dataclasses import dataclass
from datetime import datetime
from typing import final
from uuid import UUID

from show2go.modules.account.domain.value_objects.enums import OrgReqStatus


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class OrganizerRequestDTO:
    """Данные заявки на организатора для передачи между слоями."""

    id: UUID
    account_id: UUID
    status: OrgReqStatus
    brand_name: str
    inn: str | None
    comment: str | None
    admin_comment: str | None
    created_at: datetime
    updated_at: datetime
    account_email: str | None = None
    # Реквизиты для выплат (этап В)
    legal_name: str | None = None
    kpp: str | None = None
    settlement_account: str | None = None
    bik: str | None = None
    bank_name: str | None = None


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class CreateOrganizerRequestDTO:
    """Команда создания заявки на статус организатора."""

    account_id: UUID
    brand_name: str
    inn: str | None
    comment: str | None
    account_email: str | None = None
    account_name: str | None = None
    # Реквизиты для выплат (этап В)
    legal_name: str | None = None
    kpp: str | None = None
    settlement_account: str | None = None
    bik: str | None = None
    bank_name: str | None = None
