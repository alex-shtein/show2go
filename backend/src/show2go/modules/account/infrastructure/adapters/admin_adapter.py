"""In-process адаптер admin для account (единственная реализация, без Protocol)."""

from uuid import UUID

from show2go.modules.account.application.dtos.organizer_request import (
    CreateOrganizerRequestDTO as AccountCreateDTO,
    OrganizerRequestDTO as AccountRequestDTO,
)
from show2go.modules.account.domain.value_objects.enums import OrgReqStatus
from show2go.modules.admin.application.dtos.organizer_request import (
    CreateOrganizerRequestDTO as AdminCreateDTO,
    OrganizerRequestDTO as AdminRequestDTO,
)
from show2go.modules.admin.application.use_cases.organizer_request import (
    CreateOrganizerRequestUseCase,
    GetRequestsByAccountUseCase,
)


def _to_account_dto(r: AdminRequestDTO) -> AccountRequestDTO:
    return AccountRequestDTO(
        id=r.id,
        account_id=r.account_id,
        status=OrgReqStatus(r.status),
        brand_name=r.brand_name,
        inn=r.inn,
        comment=r.description,
        admin_comment=r.admin_comment,
        created_at=r.created_at,
        updated_at=r.updated_at,
        account_email=r.account_email,
        legal_name=r.legal_name,
        kpp=r.kpp,
        settlement_account=r.settlement_account,
        bik=r.bik,
        bank_name=r.bank_name,
    )


class AccountAdminAdapter:
    """Транслирует admin-данные для account через use cases admin."""

    def __init__(
        self,
        create_request: CreateOrganizerRequestUseCase,
        get_by_account: GetRequestsByAccountUseCase,
    ) -> None:
        self._create_request = create_request
        self._get_by_account = get_by_account

    async def create_organizer_request(self, dto: AccountCreateDTO) -> AccountRequestDTO:
        admin_dto = AdminCreateDTO(
            account_id=dto.account_id,
            brand_name=dto.brand_name,
            inn=dto.inn or "",
            description=dto.comment or "",
            legal_name=dto.legal_name,
            kpp=dto.kpp,
            settlement_account=dto.settlement_account,
            bik=dto.bik,
            bank_name=dto.bank_name,
            account_email=dto.account_email,
            account_name=dto.account_name,
        )
        result = await self._create_request.execute(admin_dto)
        return _to_account_dto(result)

    async def get_my_organizer_requests(self, account_id: UUID) -> list[AccountRequestDTO]:
        results = await self._get_by_account.execute(account_id)
        return [_to_account_dto(r) for r in results]
