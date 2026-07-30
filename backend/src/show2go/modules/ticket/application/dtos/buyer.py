"""DTO покупателя для саги покупки билета."""

from dataclasses import dataclass
from typing import final


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class BuyerDTO:
    first_name: str
    last_name: str
    email: str | None = None
    username: str | None = None
