"""In-process адаптер account для auth (вместо httpx-клиента).

Реализует auth.AccountServiceProtocol, переиспользуя use cases account
на общей request-сессии.
"""

from datetime import date
from typing import Literal
from uuid import UUID

from show2go.modules.account.application.dtos.profile import CreateProfileDTO
from show2go.modules.account.application.interfaces.uow import UoWProtocol as AccountUoW
from show2go.modules.account.application.use_cases.profile import CreateProfileUseCase
from show2go.modules.account.domain.value_objects.enums import Gender


class AuthAccountAdapter:
    """Реализует auth.AccountServiceProtocol через use cases account."""

    def __init__(self, create_profile: CreateProfileUseCase, uow: AccountUoW) -> None:
        self._create_profile = create_profile
        self._uow = uow

    async def create_account(
        self,
        account_id: UUID,
        email: str,
        username: str,
        first_name: str,
        last_name: str,
        gender: Literal["m", "w"],
        birth_date: str | date | None = None,
    ) -> None:
        if isinstance(birth_date, str):
            birth_date = date.fromisoformat(birth_date)
        dto = CreateProfileDTO(
            account_id=account_id,
            email=email,
            username=username,
            first_name=first_name,
            last_name=last_name,
            gender=Gender(gender),
            birth_date=birth_date,
        )
        await self._create_profile.execute(dto)

    async def is_username_taken(self, username: str) -> bool:
        return await self._uow.profiles.get_by_username(username) is not None
