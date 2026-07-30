"""Запросы для заявок организаторов."""

from pydantic import BaseModel, field_validator


def _digits_or_none(value: str | None, *, length: int, name: str) -> str | None:
    """Реквизит либо не указан, либо ровно N цифр."""
    if value is None:
        return None
    value = value.strip()
    if not value:
        return None
    if not value.isdigit() or len(value) != length:
        raise ValueError(f"{name} должен состоять из {length} цифр")
    return value


class CreateOrganizerRequestRequest(BaseModel):
    brand_name: str
    inn: str
    description: str
    # Платёжные реквизиты для выплат (этап В). На уровне API необязательны:
    # без них организатор заводится, но выплату по нему не собрать.
    legal_name: str | None = None
    kpp: str | None = None
    settlement_account: str | None = None
    bik: str | None = None
    bank_name: str | None = None

    @field_validator("kpp")
    @classmethod
    def _check_kpp(cls, v: str | None) -> str | None:
        return _digits_or_none(v, length=9, name="КПП")

    @field_validator("settlement_account")
    @classmethod
    def _check_account(cls, v: str | None) -> str | None:
        return _digits_or_none(v, length=20, name="Расчётный счёт")

    @field_validator("bik")
    @classmethod
    def _check_bik(cls, v: str | None) -> str | None:
        return _digits_or_none(v, length=9, name="БИК")


class RejectRequestBody(BaseModel):
    admin_comment: str | None = None
