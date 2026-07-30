"""E2E: флоу заявок на статус организатора.

Покрывает межсервисное взаимодействие:
  account-service → admin-service (create request)
  admin-service   → account-service (activate organizer on approve)
"""

import uuid

import pytest
import httpx

from tests.e2e.conftest import GATEWAY


# ─── Хелперы ─────────────────────────────────────────────────────────────────
async def _submit_request(http: httpx.AsyncClient, user: dict) -> dict:
    r = await http.post(
        f"{GATEWAY}/api/v1/organizers/requests",
        json={
            "brand_name": "ООО E2E-Тест",
            "inn":        "1234567890",
            "comment":    "Продаём билеты на концерты",
        },
        headers=user["auth_headers"],
    )
    assert r.status_code == 201, f"submit request failed: {r.text}"
    return r.json()


# ─── Тесты ───────────────────────────────────────────────────────────────────
class TestSubmitOrganizerRequest:
    async def test_creates_request_in_admin_service(self, http, user):
        """account-service проксирует заявку в admin-service и возвращает корректный ответ."""
        req = await _submit_request(http, user)

        assert req["status"] == "pending"
        assert req["brand_name"] == "ООО E2E-Тест"
        assert req["comment"] == "Продаём билеты на концерты"
        assert req["inn"] == "1234567890"
        assert req["updated_at"] is not None

    async def test_request_visible_in_admin_panel(self, http, user, admin_user):
        """Созданная заявка видна администратору."""
        req = await _submit_request(http, user)

        r = await http.get(
            f"{GATEWAY}/api/v1/admin/organizer-requests?status=pending",
            headers=admin_user["auth_headers"],
        )
        assert r.status_code == 200
        ids = [item["id"] for item in r.json()]
        assert req["id"] in ids

    async def test_request_carries_account_email(self, http, user, admin_user):
        """admin-service сохраняет email заявителя при создании."""
        await _submit_request(http, user)

        r = await http.get(
            f"{GATEWAY}/api/v1/admin/organizer-requests?status=pending",
            headers=admin_user["auth_headers"],
        )
        items = r.json()
        mine = next((i for i in items if i["account_id"] == str(user["account_id"])), None)
        assert mine is not None
        assert mine["account_email"] == user["email"]


class TestApproveOrganizerRequest:
    async def test_approve_activates_organizer_in_account_service(self, http, user, admin_user, pg):
        """approve → activate-organizer: профиль организатора создаётся в account."""
        req = await _submit_request(http, user)

        r = await http.post(
            f"{GATEWAY}/api/v1/admin/organizer-requests/{req['id']}/approve",
            headers=admin_user["auth_headers"],
        )
        assert r.status_code == 201, f"approve failed: {r.text}"
        assert r.json()["status"] == "approved"

        # Организатор создан на стороне account (раньше проверяли через /internal)
        org_exists = await pg.fetchval(
            "SELECT EXISTS(SELECT 1 FROM accounts.organizers WHERE account_id = $1)",
            user["account_id"],
        )
        assert org_exists is True

    async def test_approve_updates_request_status(self, http, user, admin_user, pg):
        """После одобрения статус заявки в БД = approved."""
        req = await _submit_request(http, user)

        await http.post(
            f"{GATEWAY}/api/v1/admin/organizer-requests/{req['id']}/approve",
            headers=admin_user["auth_headers"],
        )

        status = await pg.fetchval(
            "SELECT status FROM admin.organizer_requests WHERE id = $1::uuid",
            req["id"],
        )
        assert status == "approved"

    async def test_cannot_approve_twice(self, http, user, admin_user):
        """Повторное одобрение возвращает ошибку, а не 500."""
        req = await _submit_request(http, user)

        await http.post(
            f"{GATEWAY}/api/v1/admin/organizer-requests/{req['id']}/approve",
            headers=admin_user["auth_headers"],
        )
        r = await http.post(
            f"{GATEWAY}/api/v1/admin/organizer-requests/{req['id']}/approve",
            headers=admin_user["auth_headers"],
        )
        assert r.status_code in (400, 409, 422)

    async def test_approve_failure_does_not_corrupt_db(self, http, admin_user, pg):
        """Если профиля в account нет — статус заявки остаётся pending (откат транзакции)."""
        # Заявка-сирота напрямую в БД: account_id без профиля в accounts.profiles
        req_id = uuid.uuid4()
        await pg.execute(
            """INSERT INTO admin.organizer_requests
               (id, account_id, brand_name, inn, description, status, created_at, updated_at)
               VALUES ($1, '00000000-0000-0000-0000-000000000000',
                       'Orphan Corp', '0000000000', 'Нет профиля', 'pending', now(), now())""",
            req_id,
        )

        try:
            r2 = await http.post(
                f"{GATEWAY}/api/v1/admin/organizer-requests/{req_id}/approve",
                headers=admin_user["auth_headers"],
            )
            # activate-organizer для несуществующего account_id → 404 → admin 4xx/500
            assert r2.status_code in (400, 404, 422, 500)

            # Ключевое: статус в БД НЕ должен стать approved
            status = await pg.fetchval(
                "SELECT status FROM admin.organizer_requests WHERE id = $1::uuid", req_id
            )
            assert status == "pending", f"статус испорчен: {status}"
        finally:
            await pg.execute(
                "DELETE FROM admin.organizer_requests WHERE id = $1::uuid", req_id
            )


class TestRejectOrganizerRequest:
    async def test_reject_sets_status_and_saves_comment(self, http, user, admin_user):
        """Отклонение сохраняет статус rejected и admin_comment."""
        req = await _submit_request(http, user)

        r = await http.post(
            f"{GATEWAY}/api/v1/admin/organizer-requests/{req['id']}/reject",
            headers=admin_user["auth_headers"],
            json={"admin_comment": "Недостаточно информации"},
        )
        assert r.status_code == 201, f"reject failed: {r.text}"
        body = r.json()
        assert body["status"] == "rejected"
        assert body["admin_comment"] == "Недостаточно информации"

    async def test_reject_without_comment_is_allowed(self, http, user, admin_user):
        """Отклонение без комментария не должно падать."""
        req = await _submit_request(http, user)

        r = await http.post(
            f"{GATEWAY}/api/v1/admin/organizer-requests/{req['id']}/reject",
            headers=admin_user["auth_headers"],
            json={},
        )
        assert r.status_code == 201
        assert r.json()["status"] == "rejected"

    async def test_cannot_reject_approved_request(self, http, user, admin_user):
        """Нельзя отклонить уже одобренную заявку."""
        req = await _submit_request(http, user)

        await http.post(
            f"{GATEWAY}/api/v1/admin/organizer-requests/{req['id']}/approve",
            headers=admin_user["auth_headers"],
        )
        r = await http.post(
            f"{GATEWAY}/api/v1/admin/organizer-requests/{req['id']}/reject",
            headers=admin_user["auth_headers"],
            json={"admin_comment": "Поздно"},
        )
        assert r.status_code in (400, 409, 422)

    async def test_rejected_request_visible_in_rejected_tab(self, http, user, admin_user):
        """Отклонённая заявка появляется в tab=rejected и не в pending."""
        req = await _submit_request(http, user)
        await http.post(
            f"{GATEWAY}/api/v1/admin/organizer-requests/{req['id']}/reject",
            headers=admin_user["auth_headers"],
            json={"admin_comment": "Test"},
        )

        r_rejected = await http.get(
            f"{GATEWAY}/api/v1/admin/organizer-requests?status=rejected",
            headers=admin_user["auth_headers"],
        )
        r_pending = await http.get(
            f"{GATEWAY}/api/v1/admin/organizer-requests?status=pending",
            headers=admin_user["auth_headers"],
        )
        rejected_ids = [i["id"] for i in r_rejected.json()]
        pending_ids  = [i["id"] for i in r_pending.json()]

        assert req["id"] in rejected_ids
        assert req["id"] not in pending_ids
