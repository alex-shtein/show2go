"""Запросы для управления аккаунтами и ролями."""

from pydantic import BaseModel


class SetRoleRequest(BaseModel):
    role: str


class SetCashbackRequest(BaseModel):
    cashback_percent: float


class SetCommissionRequest(BaseModel):
    commission_percent: float
