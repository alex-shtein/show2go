"""Схемы запросов internal-эндпоинтов."""

from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from show2go.modules.account.domain.value_objects.enums import Gender


class CreateProfileBody(BaseModel):
    """Тело запроса на создание профиля от auth-service."""

    id: UUID
    email: str
    username: str
    first_name: str
    last_name: str
    gender: Gender
    birth_date: date | None = None


class ActivateOrganizerBody(BaseModel):
    """Тело запроса на активацию организатора от admin-service."""

    brand_name: str = Field(..., min_length=1, max_length=100)
    inn: str | None = None
    description: str | None = None
    logo_url: str | None = None
    website_url: str | None = None


class BalanceOperationBody(BaseModel):
    """Тело запроса на операцию с балансом ShowCash."""

    amount: Decimal = Field(..., gt=0)
    transaction_id: UUID | None = None
