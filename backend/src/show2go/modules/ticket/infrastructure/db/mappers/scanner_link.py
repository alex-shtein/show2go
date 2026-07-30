"""Маппер сканер-ссылки."""

from show2go.modules.ticket.domain.entities.scanner_link import ScannerLinkEntity
from show2go.modules.ticket.infrastructure.db.models.scanner_link import ScannerLinkModel


class ScannerLinkMapper:
    @staticmethod
    def to_entity(model: ScannerLinkModel) -> ScannerLinkEntity:
        return ScannerLinkEntity(
            id=model.id,
            event_id=model.event_id,
            organizer_id=model.organizer_id,
            token=model.token,
            name=model.name,
            activated_at=model.activated_at,
            expires_at=model.expires_at,
            created_at=model.created_at,
        )

    @staticmethod
    def to_model(entity: ScannerLinkEntity) -> ScannerLinkModel:
        return ScannerLinkModel(
            id=entity.id,
            event_id=entity.event_id,
            organizer_id=entity.organizer_id,
            token=entity.token,
            name=entity.name,
            activated_at=entity.activated_at,
            expires_at=entity.expires_at,
            created_at=entity.created_at,
        )
