"""Доменная сущность тарифа билета."""

from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from decimal import Decimal
from typing import final
from uuid import UUID

from show2go.modules.event.domain.exceptions import DomainValidationError


class TierError(Exception):
    """Нарушение бизнес-правила тарифа."""


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class TicketTierEntity:
    """Тариф билета на событие (vip, стандарт, для девушек и т.д.)."""

    id: UUID
    event_id: UUID
    name: str
    description: str
    price: Decimal
    total: int
    left: int
    is_open: bool = True
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        if not 1 <= len(self.name) <= 100:
            raise DomainValidationError("Название тарифа должно быть от 1 до 100 символов")
        if self.price < Decimal(0):
            raise DomainValidationError("Цена тарифа не может быть отрицательной")
        if self.total < 1:
            raise DomainValidationError("Количество билетов в тарифе должно быть не менее 1")
        if not 0 <= self.left <= self.total:
            raise DomainValidationError("Остаток билетов должен быть в диапазоне [0, total]")

    def decrement(self) -> "TicketTierEntity":
        """Резервирует один билет в тарифе."""
        if not self.is_open:
            raise TierError("Продажи по этому тарифу закрыты")
        if self.left <= 0:
            raise TierError("Билеты по этому тарифу закончились")
        return replace(self, left=self.left - 1)

    def increment(self) -> "TicketTierEntity":
        """Возвращает один билет в тариф (компенсирующий вызов)."""
        if self.left >= self.total:
            raise TierError("Количество билетов уже максимальное")
        return replace(self, left=self.left + 1)

    def update_price(self, price: Decimal) -> "TicketTierEntity":
        """Обновляет цену тарифа."""
        if price < Decimal(0):
            raise DomainValidationError("Цена не может быть отрицательной")
        return replace(self, price=price)

    def update_name(self, name: str) -> "TicketTierEntity":
        """Обновляет название тарифа."""
        name = name.strip()
        if not 1 <= len(name) <= 100:
            raise DomainValidationError("Название тарифа должно быть от 1 до 100 символов")
        return replace(self, name=name)

    def update_description(self, description: str) -> "TicketTierEntity":
        """Обновляет описание тарифа."""
        return replace(self, description=description or "")

    def update_total(self, total: int) -> "TicketTierEntity":
        """Обновляет количество билетов. Нельзя опустить ниже уже проданных."""
        sold = self.total - self.left
        if total < 1:
            raise DomainValidationError("Количество билетов должно быть не менее 1")
        if total < sold:
            raise DomainValidationError(f"Нельзя уменьшить количество ниже уже проданных ({sold})")
        return replace(self, total=total, left=total - sold)

    def close_sales(self) -> "TicketTierEntity":
        """Закрывает продажи по тарифу (необратимо в рамках жизненного цикла)."""
        return replace(self, is_open=False)

    def open_sales(self) -> "TicketTierEntity":
        """Открывает продажи по тарифу."""
        return replace(self, is_open=True)
