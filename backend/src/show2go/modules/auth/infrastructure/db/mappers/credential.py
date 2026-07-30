"""Маппер между CredentialEntity и CredentialModel."""

from show2go.modules.auth.domain.entities.credential import CredentialEntity
from show2go.modules.auth.domain.value_objects.consent import Consent
from show2go.modules.auth.infrastructure.db.models.credential import CredentialModel


class CredentialDbMapper:
    """Конвертирует между доменной сущностью и ORM-моделью."""

    @staticmethod
    def to_entity(model: CredentialModel) -> CredentialEntity:
        """Конвертирует ORM-модель в доменную сущность."""
        consent = (
            Consent(
                consented_at=model.consented_at,
                terms_version=model.terms_version or "",
                privacy_version=model.privacy_version or "",
            )
            if model.consented_at is not None
            else None
        )
        return CredentialEntity(
            id=model.id,
            email=model.email,
            hashed_password=model.hashed_password,
            is_active=model.is_active,
            is_banned=model.is_banned,
            is_organizer=model.is_organizer,
            role=model.role,
            created_at=model.created_at,
            consent=consent,
        )

    @staticmethod
    def to_model(entity: CredentialEntity) -> CredentialModel:
        """Конвертирует доменную сущность в ORM-модель."""
        return CredentialModel(
            id=entity.id,
            email=entity.email,
            hashed_password=entity.hashed_password,
            is_active=entity.is_active,
            is_banned=entity.is_banned,
            is_organizer=entity.is_organizer,
            role=entity.role,
            created_at=entity.created_at,
            consented_at=entity.consent.consented_at if entity.consent else None,
            terms_version=entity.consent.terms_version if entity.consent else None,
            privacy_version=entity.consent.privacy_version if entity.consent else None,
        )
