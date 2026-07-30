"""Доменная сущность заявки на возврат билета.

Жизненный цикл: new (создана пользователем) → confirmed (админ подтвердил,
деньги/ShowCash возвращены, слот освобождён) | rejected (админ отклонил).
Снапшоты (event_title/buyer_email/amount_rub) — для отображения в админке
без похода в event/ticket.
"""

from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from decimal import Decimal
from typing import Literal, final
from uuid import UUID

from show2go.modules.ticket.domain.exceptions import RefundRequestResolvedError

RefundStatus = Literal["new", "confirmed", "rejected"]

_TRANSITIONS: dict[str, set[str]] = {
    "new": {"confirmed", "rejected"},
    "confirmed": set(),
    "rejected": set(),
}


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class RefundRequestEntity:
    """Заявка пользователя на возврат купленного билета."""

    id: UUID
    ticket_id: UUID
    account_id: UUID
    amount_rub: Decimal            # рублёвая часть к возврату (снапшот)
    reason: str | None = None      # причина от пользователя
    status: RefundStatus = "new"
    admin_comment: str | None = None  # причина отказа
    event_title: str | None = None    # снапшот для админки
    buyer_email: str | None = None    # снапшот для админки
    resolved_at: datetime | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def _transit(self, new_status: RefundStatus) -> "RefundRequestEntity":
        if new_status not in _TRANSITIONS[self.status]:
            raise RefundRequestResolvedError("Заявка на возврат уже рассмотрена")
        return replace(self, status=new_status, resolved_at=datetime.now(UTC))

    def confirm(self) -> "RefundRequestEntity":
        return self._transit("confirmed")

    def reject(self, admin_comment: str | None = None) -> "RefundRequestEntity":
        return replace(self._transit("rejected"), admin_comment=admin_comment)
