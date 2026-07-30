"""Маппер Organizer: SQLAlchemy Model ↔ Domain Entity."""

from show2go.modules.account.domain.entities.organizer import OrganizerEntity
from show2go.modules.account.infrastructure.db.models.organizer import OrganizerModel


class OrganizerMapper:
    """Преобразует OrganizerModel ↔ OrganizerEntity."""

    @staticmethod
    def to_entity(model: OrganizerModel) -> OrganizerEntity:
        """Преобразует OrganizerModel в OrganizerEntity."""
        return OrganizerEntity(
            id=model.id,
            account_id=model.account_id,
            brand_name=model.brand_name,
            inn=model.inn,
            description=model.description,
            logo_url=model.logo_url,
            website_url=model.website_url,
            is_verified=model.is_verified,
            legal_name=model.legal_name,
            kpp=model.kpp,
            settlement_account=model.settlement_account,
            bik=model.bik,
            bank_name=model.bank_name,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    @staticmethod
    def to_model(entity: OrganizerEntity) -> OrganizerModel:
        """Преобразует OrganizerEntity в OrganizerModel."""
        model = OrganizerModel()
        model.id = entity.id
        model.account_id = entity.account_id
        model.brand_name = entity.brand_name
        model.inn = entity.inn
        model.description = entity.description
        model.logo_url = entity.logo_url
        model.website_url = entity.website_url
        model.is_verified = entity.is_verified
        model.legal_name = entity.legal_name
        model.kpp = entity.kpp
        model.settlement_account = entity.settlement_account
        model.bik = entity.bik
        model.bank_name = entity.bank_name
        model.created_at = entity.created_at
        model.updated_at = entity.updated_at
        return model
