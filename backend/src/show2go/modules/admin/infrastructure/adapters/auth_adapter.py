"""In-process адаптер auth для admin (единственная реализация, без Protocol)."""

from uuid import UUID

from show2go.modules.admin.application.dtos.credential import CredentialDTO
from show2go.modules.auth.application.use_cases.auth import (
    GetAllCredentialsUseCase,
    SetBannedUseCase,
    SetOrganizerUseCase,
    SetRoleUseCase,
)


class AdminAuthAdapter:
    """Транслирует auth-данные для admin через use cases auth."""

    def __init__(
        self,
        set_role: SetRoleUseCase,
        set_banned: SetBannedUseCase,
        set_organizer: SetOrganizerUseCase,
        get_all: GetAllCredentialsUseCase,
    ) -> None:
        self._set_role = set_role
        self._set_banned = set_banned
        self._set_organizer = set_organizer
        self._get_all = get_all

    async def set_role(self, credential_id: UUID, role: str) -> None:
        await self._set_role.execute(credential_id, role)

    async def set_banned(self, credential_id: UUID, is_banned: bool) -> None:
        await self._set_banned.execute(credential_id, is_banned)

    async def set_organizer(self, credential_id: UUID, is_organizer: bool) -> None:
        await self._set_organizer.execute(credential_id, is_organizer)

    async def get_all_credentials(self) -> list[CredentialDTO]:
        credentials = await self._get_all.execute()
        return [
            CredentialDTO(id=c.id, email=c.email, role=c.role, is_organizer=c.is_organizer)
            for c in credentials
        ]
