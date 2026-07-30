"""Запросы для билетов."""

from uuid import UUID

from pydantic import BaseModel


class PurchaseTicketRequest(BaseModel):
    event_id: UUID
    tier_id: UUID
    use_showcash: bool = False  # применить ShowCash как скидку, остаток — рублями


class ScanTicketRequest(BaseModel):
    qr_token: str


class ScanWithSessionRequest(BaseModel):
    qr_token: str


class CreateScannerLinkRequest(BaseModel):
    name: str | None = None


class RequestRefundRequest(BaseModel):
    reason: str  # причина возврата от пользователя — обязательна


class RejectRefundRequest(BaseModel):
    admin_comment: str | None = None  # причина отказа
