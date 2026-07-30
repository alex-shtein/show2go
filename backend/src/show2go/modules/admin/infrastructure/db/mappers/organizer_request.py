"""Маппер заявки организатора."""

from show2go.modules.admin.domain.entities.organizer_request import OrganizerRequestEntity
from show2go.modules.admin.infrastructure.db.models.organizer_request import OrganizerRequestModel


class OrganizerRequestMapper:
    @staticmethod
    def to_entity(model: OrganizerRequestModel) -> OrganizerRequestEntity:
        return OrganizerRequestEntity(
            id=model.id,
            account_id=model.account_id,
            brand_name=model.brand_name,
            inn=model.inn,
            description=model.description,
            legal_name=model.legal_name,
            kpp=model.kpp,
            settlement_account=model.settlement_account,
            bik=model.bik,
            bank_name=model.bank_name,
            status=model.status,  # type: ignore[arg-type]
            organizer_id=model.organizer_id,
            admin_comment=model.admin_comment,
            account_email=model.account_email,
            account_name=model.account_name,
            reviewed_at=model.reviewed_at,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    @staticmethod
    def to_model(entity: OrganizerRequestEntity) -> OrganizerRequestModel:
        return OrganizerRequestModel(
            id=entity.id,
            account_id=entity.account_id,
            brand_name=entity.brand_name,
            inn=entity.inn,
            description=entity.description,
            legal_name=entity.legal_name,
            kpp=entity.kpp,
            settlement_account=entity.settlement_account,
            bik=entity.bik,
            bank_name=entity.bank_name,
            status=entity.status,
            organizer_id=entity.organizer_id,
            admin_comment=entity.admin_comment,
            account_email=entity.account_email,
            account_name=entity.account_name,
            reviewed_at=entity.reviewed_at,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )
