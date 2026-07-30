"""Доменная сущность организатора."""

from dataclasses import dataclass
from datetime import datetime
from typing import final
from uuid import UUID

from show2go.modules.account.domain.exceptions import DomainValidationError


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class OrganizerEntity:
    """Профиль организатора — 1:1 с Profile."""

    id: UUID
    account_id: UUID
    brand_name: str
    created_at: datetime
    updated_at: datetime
    inn: str | None = None
    description: str | None = None
    logo_url: str | None = None
    website_url: str | None = None
    is_verified: bool = False
    # Платёжные реквизиты для выплат (агентская схема, этап В).
    # Необязательны: организаторы, заведённые до их появления, живут без них.
    legal_name: str | None = None          # наименование ЮЛ/ИП
    kpp: str | None = None                  # КПП (9 цифр; у ИП/самозанятого нет)
    settlement_account: str | None = None   # расчётный счёт (20 цифр)
    bik: str | None = None                  # БИК банка (9 цифр)
    bank_name: str | None = None            # название банка

    def __post_init__(self) -> None:
        """Проверяет инварианты организатора."""
        if not 1 <= len(self.brand_name) <= 100:
            raise DomainValidationError("Название бренда должно содержать от 1 до 100 символов")
        if self.inn is not None and not self.inn.isdigit():
            raise DomainValidationError("ИНН должен состоять только из цифр")
        _check_digits(self.kpp, length=9, name="КПП")
        _check_digits(self.settlement_account, length=20, name="Расчётный счёт")
        _check_digits(self.bik, length=9, name="БИК")

    @property
    def has_payout_requisites(self) -> bool:
        """Готов ли организатор к выплате — есть счёт, БИК и получатель."""
        return bool(self.legal_name and self.settlement_account and self.bik)


def _check_digits(value: str | None, *, length: int, name: str) -> None:
    """Реквизит либо не задан, либо ровно N цифр."""
    if value is None or value == "":
        return
    if not value.isdigit() or len(value) != length:
        raise DomainValidationError(f"{name} должен состоять из {length} цифр")
