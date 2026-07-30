"""Unit-тесты use cases управления аккаунтами и ролями."""

from uuid import uuid4

import pytest

from show2go.modules.admin.application.exceptions import ValidationError

from show2go.modules.admin.application.use_cases.admin_management import (
    BanAccountUseCase,
    GetAllAccountsUseCase,
    GetAllAdminsUseCase,
    SetRoleUseCase,
    UnbanAccountUseCase,
)
from tests.modules.admin.unit.conftest import StubAccountService, StubAuthService, make_account, make_credential, StubEmailService


# ─── GetAllAccountsUseCase ────────────────────────────────────────────────────

async def test_get_all_accounts_returns_list():
    accounts = [make_account(), make_account()]
    credentials = [make_credential(id=a.id) for a in accounts]
    use_case = GetAllAccountsUseCase(
        _account_service=StubAccountService(accounts),
        _auth_service=StubAuthService(credentials),
    )

    result = await use_case.execute()

    assert len(result) == 2


async def test_get_all_accounts_empty():
    use_case = GetAllAccountsUseCase(
        _account_service=StubAccountService([]),
        _auth_service=StubAuthService([]),
    )

    result = await use_case.execute()

    assert result == []


# ─── BanAccountUseCase ────────────────────────────────────────────────────────

async def test_ban_account_calls_both_services():
    account_id = uuid4()
    account_svc = StubAccountService()
    auth_svc = StubAuthService()
    use_case = BanAccountUseCase(_account_service=account_svc, _auth_service=auth_svc)

    await use_case.execute(account_id)

    assert account_id in account_svc.banned
    assert (account_id, True) in auth_svc.set_banned_calls


# ─── UnbanAccountUseCase ──────────────────────────────────────────────────────

async def test_unban_account_calls_both_services():
    account_id = uuid4()
    account_svc = StubAccountService()
    auth_svc = StubAuthService()
    use_case = UnbanAccountUseCase(_account_service=account_svc, _auth_service=auth_svc)

    await use_case.execute(account_id)

    assert account_id in account_svc.unbanned
    assert (account_id, False) in auth_svc.set_banned_calls


# ─── SetRoleUseCase ───────────────────────────────────────────────────────────

@pytest.mark.parametrize("role", ["user", "admin", "superadmin"])
async def test_set_role_valid(role: str):
    account_id = uuid4()
    auth_svc = StubAuthService()
    use_case = SetRoleUseCase(_auth_service=auth_svc)

    await use_case.execute(account_id, role)

    assert (account_id, role) in auth_svc.set_role_calls


@pytest.mark.parametrize("role", ["moderator", "", "ADMIN", "superUser", "god"])
async def test_set_role_invalid_raises(role: str):
    use_case = SetRoleUseCase(_auth_service=StubAuthService())

    with pytest.raises(ValidationError):
        await use_case.execute(uuid4(), role)


# ─── GetAllAdminsUseCase ──────────────────────────────────────────────────────

async def test_get_all_admins_filters_only_admins():
    admin_id = uuid4()
    superadmin_id = uuid4()
    user_id = uuid4()

    accounts = [
        make_account(id=admin_id, email="admin@x.com"),
        make_account(id=superadmin_id, email="super@x.com"),
        make_account(id=user_id, email="user@x.com"),
    ]
    credentials = [
        make_credential(id=admin_id, role="admin"),
        make_credential(id=superadmin_id, role="superadmin"),
        make_credential(id=user_id, role="user"),
    ]

    use_case = GetAllAdminsUseCase(
        _account_service=StubAccountService(accounts),
        _auth_service=StubAuthService(credentials),
    )

    result = await use_case.execute()

    assert len(result) == 2
    ids = {acc.id for acc in result}
    assert admin_id in ids
    assert superadmin_id in ids
    assert user_id not in ids


async def test_get_all_admins_assigns_role():
    acc_id = uuid4()
    accounts = [make_account(id=acc_id)]
    credentials = [make_credential(id=acc_id, role="admin")]

    use_case = GetAllAdminsUseCase(
        _account_service=StubAccountService(accounts),
        _auth_service=StubAuthService(credentials),
    )

    result = await use_case.execute()

    assert result[0].role == "admin"


async def test_get_all_admins_account_without_credential_skipped():
    """Аккаунт без совпадающего credential считается user и не возвращается."""
    acc_id = uuid4()
    accounts = [make_account(id=acc_id)]
    credentials = []  # нет соответствующего credential

    use_case = GetAllAdminsUseCase(
        _account_service=StubAccountService(accounts),
        _auth_service=StubAuthService(credentials),
    )

    result = await use_case.execute()

    assert result == []


async def test_get_all_admins_empty_accounts():
    use_case = GetAllAdminsUseCase(
        _account_service=StubAccountService([]),
        _auth_service=StubAuthService([make_credential(role="admin")]),
    )

    result = await use_case.execute()

    assert result == []
