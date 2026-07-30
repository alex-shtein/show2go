"""Схемы запросов организатора."""

from pydantic import BaseModel, Field, field_validator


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


class UpdateOrganizerBody(BaseModel):
    """Тело запроса на обновление профиля организатора."""

    brand_name: str | None = Field(None, min_length=1, max_length=100)
    inn: str | None = None
    description: str | None = None
    logo_url: str | None = None
    website_url: str | None = None


class CreateOrganizerRequestBody(BaseModel):
    """Тело запроса на создание заявки организатора."""

    brand_name: str = Field(..., min_length=1, max_length=100)
    inn: str | None = None
    comment: str | None = None
    # Реквизиты для выплат (этап В): организатор указывает их при подаче заявки,
    # при одобрении они копируются в его профиль.
    legal_name: str | None = Field(None, max_length=255)
    kpp: str | None = None
    settlement_account: str | None = None
    bik: str | None = None
    bank_name: str | None = Field(None, max_length=255)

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
