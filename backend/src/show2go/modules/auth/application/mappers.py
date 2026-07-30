"""Маппер учётных данных entity → DTO."""

from show2go.modules.auth.application.dtos.auth import CredentialDTO
from show2go.modules.auth.domain.entities.credential import CredentialEntity


class CredentialMapper:
    """Преобразует CredentialEntity в CredentialDTO."""

    @staticmethod
    def to_dto(entity: CredentialEntity) -> CredentialDTO:
        """Конвертирует сущность в DTO."""
        return CredentialDTO(
            id=entity.id,
            email=entity.email,
            is_active=entity.is_active,
            is_banned=entity.is_banned,
            is_organizer=entity.is_organizer,
            role=entity.role,
        )
