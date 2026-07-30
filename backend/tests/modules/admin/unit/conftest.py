"""Общие стабы и фикстуры для unit-тестов admin-service."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest

from show2go.modules.admin.application.dtos.account import AccountDTO
from show2go.modules.admin.application.dtos.credential import CredentialDTO
from show2go.modules.admin.domain.entities.organizer_request import OrganizerRequestEntity


# ─── Фабрики сущностей ────────────────────────────────────────────────────────

def make_account(
    id: UUID | None = None,
    email: str = "user@example.com",
    username: str = "user1",
    role: str = "user",
    is_banned: bool = False,
) -> AccountDTO:
    return AccountDTO(
        id=id or uuid4(),
        email=email,
        username=username,
        first_name="Иван",
        last_name="Иванов",
        is_organizer=False,
        is_banned=is_banned,
        showcash_balance=0.0,
        created_at="2024-01-01T00:00:00",
        role=role,
    )


def make_credential(
    id: UUID | None = None,
    email: str = "user@example.com",
    role: str = "user",
) -> CredentialDTO:
    return CredentialDTO(id=id or uuid4(), email=email, role=role)


def make_request(
    id: UUID | None = None,
    account_id: UUID | None = None,
    status: str = "pending",
    with_requisites: bool = False,
) -> OrganizerRequestEntity:
    requisites = (
        {
            "legal_name": "ООО «МойБренд»",
            "kpp": "770101001",
            "settlement_account": "40702810900000012345",
            "bik": "044525225",
            "bank_name": "ПАО Сбербанк",
        }
        if with_requisites
        else {}
    )
    return OrganizerRequestEntity(
        id=id or uuid4(),
        account_id=account_id or uuid4(),
        brand_name="МойБренд",
        inn="123456789012",
        description="Организую мероприятия",
        status=status,  # type: ignore[arg-type]
        created_at=datetime.now(UTC),
        **requisites,
    )


# ─── Стабы HTTP-клиентов ──────────────────────────────────────────────────────

class StubEmailService:
    """Не отправляет писем — копит вызовы."""

    def __init__(self) -> None:
        self.approved: list[tuple] = []
        self.rejected: list[tuple] = []

    async def send_organizer_request_approved_email(self, to: str, brand_name: str) -> None:
        self.approved.append((to, brand_name))

    async def send_organizer_request_rejected_email(self, to: str, comment: str | None) -> None:
        self.rejected.append((to, comment))


class StubAccountService:
    def __init__(self, accounts: list[AccountDTO] | None = None) -> None:
        self.accounts = accounts or []
        self.banned: list[UUID] = []
        self.unbanned: list[UUID] = []
        self.activated: list[tuple] = []
        self.activated_requisites: list[tuple] = []

    async def get_all_accounts(self, limit: int = 20, offset: int = 0, search: str | None = None) -> list[AccountDTO]:
        return self.accounts

    async def get_accounts_by_ids(self, ids: list[UUID]) -> list[AccountDTO]:
        id_set = {str(i) for i in ids}
        return [a for a in self.accounts if str(a.id) in id_set]

    async def ban(self, account_id: UUID) -> None:
        self.banned.append(account_id)

    async def unban(self, account_id: UUID) -> None:
        self.unbanned.append(account_id)

    async def activate_organizer(
        self,
        account_id: UUID,
        brand_name: str,
        inn: str | None,
        description: str | None,
        legal_name: str | None = None,
        kpp: str | None = None,
        settlement_account: str | None = None,
        bik: str | None = None,
        bank_name: str | None = None,
    ) -> None:
        self.activated.append((account_id, brand_name, inn, description))
        self.activated_requisites.append(
            (legal_name, kpp, settlement_account, bik, bank_name)
        )


class StubAuthService:
    def __init__(self, credentials: list[CredentialDTO] | None = None) -> None:
        self.credentials = credentials or []
        self.set_role_calls: list[tuple[UUID, str]] = []
        self.set_banned_calls: list[tuple[UUID, bool]] = []

    async def get_all_credentials(self) -> list[CredentialDTO]:
        return self.credentials

    async def set_role(self, credential_id: UUID, role: str) -> None:
        self.set_role_calls.append((credential_id, role))

    async def set_banned(self, credential_id: UUID, is_banned: bool) -> None:
        self.set_banned_calls.append((credential_id, is_banned))

    async def set_organizer(self, credential_id: UUID, is_organizer: bool) -> None:
        pass


# ─── Стаб UoW ─────────────────────────────────────────────────────────────────

class StubRepository:
    def __init__(self, requests: list[OrganizerRequestEntity] | None = None) -> None:
        self._requests: list[OrganizerRequestEntity] = list(requests or [])
        self.saved: list[OrganizerRequestEntity] = []
        self.updated: list[OrganizerRequestEntity] = []

    async def get_by_id(self, request_id: UUID) -> OrganizerRequestEntity | None:
        return next((r for r in self._requests if r.id == request_id), None)

    async def get_pending(self) -> list[OrganizerRequestEntity]:
        return [r for r in self._requests if r.status == "pending"]

    async def get_by_status(self, status: str, limit: int = 20, offset: int = 0) -> list[OrganizerRequestEntity]:
        return [r for r in self._requests if r.status == status]

    async def get_by_account_id(self, account_id: UUID) -> list[OrganizerRequestEntity]:
        return [r for r in self._requests if r.account_id == account_id]

    async def save(self, request: OrganizerRequestEntity) -> None:
        self._requests.append(request)
        self.saved.append(request)

    async def update(self, request: OrganizerRequestEntity) -> None:
        self._requests = [r if r.id != request.id else request for r in self._requests]
        self.updated.append(request)


class StubUoW:
    def __init__(self, repo: StubRepository | None = None) -> None:
        self.organizer_requests = repo or StubRepository()
        self.committed = False
        self.rolled_back = False

    async def __aenter__(self) -> "StubUoW":
        return self

    async def __aexit__(self, *args: object) -> None:
        pass

    async def commit(self) -> None:
        self.committed = True

    async def rollback(self) -> None:
        self.rolled_back = True
