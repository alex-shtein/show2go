"""Репозиторий заявок организаторов."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from show2go.modules.admin.domain.entities.organizer_request import OrganizerRequestEntity
from show2go.modules.admin.infrastructure.db.mappers.organizer_request import OrganizerRequestMapper
from show2go.modules.admin.infrastructure.db.models.organizer_request import OrganizerRequestModel


class OrganizerRequestRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, request_id: UUID) -> OrganizerRequestEntity | None:
        result = await self._session.execute(
            select(OrganizerRequestModel).where(OrganizerRequestModel.id == request_id)
        )
        model = result.scalar_one_or_none()
        return OrganizerRequestMapper.to_entity(model) if model else None

    async def get_pending(self) -> list[OrganizerRequestEntity]:
        result = await self._session.execute(
            select(OrganizerRequestModel).where(OrganizerRequestModel.status == "pending")
        )
        return [OrganizerRequestMapper.to_entity(m) for m in result.scalars().all()]

    async def get_by_status(
        self,
        status: str,
        limit: int = 20,
        offset: int = 0,
    ) -> list[OrganizerRequestEntity]:
        result = await self._session.execute(
            select(OrganizerRequestModel)
            .where(OrganizerRequestModel.status == status)
            .order_by(OrganizerRequestModel.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return [OrganizerRequestMapper.to_entity(m) for m in result.scalars().all()]

    async def get_by_account_id(self, account_id: UUID) -> list[OrganizerRequestEntity]:
        result = await self._session.execute(
            select(OrganizerRequestModel).where(OrganizerRequestModel.account_id == account_id)
        )
        return [OrganizerRequestMapper.to_entity(m) for m in result.scalars().all()]

    async def save(self, request: OrganizerRequestEntity) -> None:
        model = OrganizerRequestMapper.to_model(request)
        self._session.add(model)

    async def update(self, request: OrganizerRequestEntity) -> None:
        model = OrganizerRequestMapper.to_model(request)
        await self._session.merge(model)
