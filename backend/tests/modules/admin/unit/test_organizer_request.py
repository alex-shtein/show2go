"""Unit-тесты use cases заявок организаторов."""

from uuid import uuid4

import pytest

from show2go.modules.admin.application.exceptions import ConflictError, NotFoundError

from show2go.modules.admin.application.dtos.organizer_request import CreateOrganizerRequestDTO
from show2go.modules.admin.application.use_cases.organizer_request import (
    ApproveOrganizerRequestUseCase,
    CreateOrganizerRequestUseCase,
    GetPendingRequestsUseCase,
    GetRequestsByAccountUseCase,
    RejectOrganizerRequestUseCase,
)
from tests.modules.admin.unit.conftest import StubAccountService, StubAuthService, StubRepository, StubEmailService, StubUoW, make_request


# ─── GetPendingRequestsUseCase ────────────────────────────────────────────────

async def test_get_pending_returns_only_pending():
    pending = make_request(status="pending")
    approved = make_request(status="approved")
    repo = StubRepository([pending, approved])
    use_case = GetPendingRequestsUseCase(_uow=StubUoW(repo))

    result = await use_case.execute()

    assert len(result) == 1
    assert result[0].id == pending.id
    assert result[0].status == "pending"


async def test_get_pending_empty():
    use_case = GetPendingRequestsUseCase(_uow=StubUoW(StubRepository()))

    result = await use_case.execute()

    assert result == []


# ─── GetRequestsByAccountUseCase ──────────────────────────────────────────────

async def test_get_requests_by_account_filters_correctly():
    account_id = uuid4()
    own = make_request(account_id=account_id)
    other = make_request()
    repo = StubRepository([own, other])
    use_case = GetRequestsByAccountUseCase(_uow=StubUoW(repo))

    result = await use_case.execute(account_id)

    assert len(result) == 1
    assert result[0].account_id == account_id


async def test_get_requests_by_account_no_results():
    use_case = GetRequestsByAccountUseCase(_uow=StubUoW(StubRepository([make_request()])))

    result = await use_case.execute(uuid4())

    assert result == []


# ─── CreateOrganizerRequestUseCase ───────────────────────────────────────────

async def test_create_request_saves_and_commits():
    repo = StubRepository()
    uow = StubUoW(repo)
    use_case = CreateOrganizerRequestUseCase(_uow=uow)
    dto = CreateOrganizerRequestDTO(
        account_id=uuid4(),
        brand_name="ТестБренд",
        inn="123456789012",
        description="Описание",
    )

    result = await use_case.execute(dto)

    assert result.brand_name == "ТестБренд"
    assert result.status == "pending"
    assert len(repo.saved) == 1
    assert uow.committed


async def test_create_request_returns_correct_dto():
    account_id = uuid4()
    dto = CreateOrganizerRequestDTO(
        account_id=account_id,
        brand_name="МойБренд",
        inn="987654321098",
        description="Тест",
    )
    use_case = CreateOrganizerRequestUseCase(_uow=StubUoW())

    result = await use_case.execute(dto)

    assert result.account_id == account_id
    assert result.inn == "987654321098"
    assert result.organizer_id is None


# ─── ApproveOrganizerRequestUseCase ──────────────────────────────────────────

async def test_approve_not_found_raises():
    use_case = ApproveOrganizerRequestUseCase(
        _uow=StubUoW(),
        _account_service=StubAccountService(),
        _auth_service=StubAuthService(),
        _email_service=StubEmailService(),
    )

    with pytest.raises(NotFoundError):
        await use_case.execute(uuid4())


async def test_approve_already_reviewed_raises():
    approved = make_request(status="approved")
    use_case = ApproveOrganizerRequestUseCase(
        _uow=StubUoW(StubRepository([approved])),
        _account_service=StubAccountService(),
        _auth_service=StubAuthService(),
        _email_service=StubEmailService(),
    )

    with pytest.raises(ConflictError):
        await use_case.execute(approved.id)


async def test_approve_rejected_raises():
    rejected = make_request(status="rejected")
    use_case = ApproveOrganizerRequestUseCase(
        _uow=StubUoW(StubRepository([rejected])),
        _account_service=StubAccountService(),
        _auth_service=StubAuthService(),
        _email_service=StubEmailService(),
    )

    with pytest.raises(ConflictError):
        await use_case.execute(rejected.id)


async def test_approve_pending_succeeds():
    request = make_request(status="pending")
    account_svc = StubAccountService()
    repo = StubRepository([request])
    use_case = ApproveOrganizerRequestUseCase(
        _uow=StubUoW(repo),
        _account_service=account_svc,
        _auth_service=StubAuthService(),
        _email_service=StubEmailService(),
    )

    result = await use_case.execute(request.id)

    assert result.status == "approved"
    assert result.organizer_id is not None
    assert result.reviewed_at is not None
    assert len(account_svc.activated) == 1
    assert account_svc.activated[0][0] == request.account_id


async def test_approve_commits():
    request = make_request(status="pending")
    uow = StubUoW(StubRepository([request]))
    use_case = ApproveOrganizerRequestUseCase(
        _uow=uow,
        _account_service=StubAccountService(),
        _auth_service=StubAuthService(),
        _email_service=StubEmailService(),
    )

    await use_case.execute(request.id)

    assert uow.committed


# ─── RejectOrganizerRequestUseCase ───────────────────────────────────────────

async def test_reject_not_found_raises():
    use_case = RejectOrganizerRequestUseCase(_uow=StubUoW(), _email_service=StubEmailService())

    with pytest.raises(NotFoundError):
        await use_case.execute(uuid4())


async def test_reject_already_approved_raises():
    approved = make_request(status="approved")
    use_case = RejectOrganizerRequestUseCase(_uow=StubUoW(StubRepository([approved])), _email_service=StubEmailService())

    with pytest.raises(ConflictError):
        await use_case.execute(approved.id)


async def test_reject_pending_succeeds():
    request = make_request(status="pending")
    repo = StubRepository([request])
    use_case = RejectOrganizerRequestUseCase(_uow=StubUoW(repo), _email_service=StubEmailService())

    result = await use_case.execute(request.id)

    assert result.status == "rejected"
    assert result.organizer_id is None
    assert result.reviewed_at is not None


async def test_reject_commits():
    request = make_request(status="pending")
    uow = StubUoW(StubRepository([request]))
    use_case = RejectOrganizerRequestUseCase(_uow=uow, _email_service=StubEmailService())

    await use_case.execute(request.id)

    assert uow.committed


# ─── Реквизиты для выплат (этап В) ────────────────────────────────────────────

async def test_approve_passes_requisites_to_organizer_profile():
    """При одобрении реквизиты уезжают в профиль организатора — оттуда их берут выплаты."""
    request = make_request(status="pending", with_requisites=True)
    account_svc = StubAccountService()
    use_case = ApproveOrganizerRequestUseCase(
        _uow=StubUoW(StubRepository([request])),
        _account_service=account_svc,
        _auth_service=StubAuthService(),
        _email_service=StubEmailService(),
    )

    await use_case.execute(request.id)

    assert account_svc.activated_requisites == [
        ("ООО «МойБренд»", "770101001", "40702810900000012345", "044525225", "ПАО Сбербанк")
    ]


async def test_approve_keeps_requisites_in_request():
    """Реквизиты не теряются при смене статуса заявки."""
    request = make_request(status="pending", with_requisites=True)
    use_case = ApproveOrganizerRequestUseCase(
        _uow=StubUoW(StubRepository([request])),
        _account_service=StubAccountService(),
        _auth_service=StubAuthService(),
        _email_service=StubEmailService(),
    )

    result = await use_case.execute(request.id)

    assert result.bik == "044525225"
    assert result.settlement_account == "40702810900000012345"


async def test_reject_keeps_requisites_in_request():
    request = make_request(status="pending", with_requisites=True)
    use_case = RejectOrganizerRequestUseCase(
        _uow=StubUoW(StubRepository([request])), _email_service=StubEmailService()
    )

    result = await use_case.execute(request.id, admin_comment="нет документов")

    assert result.legal_name == "ООО «МойБренд»"
    assert result.bank_name == "ПАО Сбербанк"


async def test_create_carries_requisites():
    repo = StubRepository([])
    use_case = CreateOrganizerRequestUseCase(_uow=StubUoW(repo))

    result = await use_case.execute(
        CreateOrganizerRequestDTO(
            account_id=uuid4(),
            brand_name="Бренд",
            inn="123456789012",
            description="описание",
            legal_name="ИП Иванов И.И.",
            settlement_account="40802810900000099999",
            bik="044525225",
            bank_name="АО Альфа-Банк",
        )
    )

    assert result.legal_name == "ИП Иванов И.И."
    assert result.kpp is None  # у ИП КПП нет — это норма
    assert result.bik == "044525225"
