"""Доменная сущность заявки на статус организатора."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Literal, final
from uuid import UUID


OrgReqStatus = Literal["pending", "approved", "rejected"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class OrganizerRequestEntity:
    """Заявка пользователя на получение статуса организатора."""

    id: UUID
    account_id: UUID
    brand_name: str
    inn: str
    description: str
    # Платёжные реквизиты для выплат (агентская схема, этап В).
    # Nullable: заявки, поданные до введения реквизитов, живут без них.
    legal_name: str | None = None          # наименование ЮЛ/ИП
    kpp: str | None = None                  # КПП (у ИП/самозанятого нет)
    settlement_account: str | None = None   # расчётный счёт
    bik: str | None = None                  # БИК банка
    bank_name: str | None = None            # название банка
    status: OrgReqStatus = "pending"
    organizer_id: UUID | None = None
    admin_comment: str | None = None
    account_email: str | None = None
    account_name: str | None = None
    reviewed_at: datetime | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
