"""E2E: полный сквозной флоу платформы.

Сценарий:
  Регистрация → верификация email → логин →
  Заявка на организатора → одобрение → повторный логин (токен с is_organizer=true) →
  Создание события → одобрение модерации → публикация →
  Пополнение баланса покупателю → покупка билета →
  Проверка: баланс списан, билет создан, транзакция записана, слот уменьшился.
"""

import uuid
from decimal import Decimal

import httpx

from tests.e2e.conftest import GATEWAY, _register_and_activate


# ─── Хелперы ─────────────────────────────────────────────────────────────────

async def _become_organizer(http: httpx.AsyncClient, user: dict, admin_user: dict) -> dict:
    """Подаёт заявку на организатора и одобряет её от имени администратора.
    Возвращает обновлённый user dict с токеном организатора."""
    r = await http.post(
        f"{GATEWAY}/api/v1/organizers/requests",
        json={"brand_name": "Full-Flow Org", "inn": "9876543210", "comment": "E2E test"},
        headers=user["auth_headers"],
    )
    assert r.status_code == 201, f"submit organizer request failed: {r.text}"
    req_id = r.json()["id"]

    r = await http.post(
        f"{GATEWAY}/api/v1/admin/organizer-requests/{req_id}/approve",
        headers=admin_user["auth_headers"],
    )
    assert r.status_code == 201, f"approve organizer request failed: {r.text}"

    # Перелогиниться — access_token теперь содержит is_organizer=true
    r = await http.post(
        f"{GATEWAY}/api/v1/auth/login",
        json={"email": user["email"], "password": user["password"]},
    )
    assert r.status_code == 200, f"re-login failed: {r.text}"
    token = r.json()["access_token"]
    return {**user, "token": token, "auth_headers": {"Authorization": f"Bearer {token}"}}


async def _create_event(http: httpx.AsyncClient, organizer: dict) -> dict:
    r = await http.post(
        f"{GATEWAY}/api/v1/events",
        json={
            "title":         "Full-Flow Concert",
            "description":   "Сквозной E2E тест",
            "categories":    ["music"],
            "venue_address": "Красная площадь, 1",
            "city":          "Москва",
            "starts_at":     "2027-09-01T20:00:00",
            "ticket_price":  150.0,
            "tickets_total": 5,
            "poster_urls":   ["https://example.com/poster.jpg"],
        },
        headers=organizer["auth_headers"],
    )
    assert r.status_code in (200, 201), f"create event failed: {r.text}"
    return r.json()


async def _approve_moderation(http: httpx.AsyncClient, event_id: str, admin_user: dict) -> None:
    r = await http.post(
        f"{GATEWAY}/api/v1/admin/events/{event_id}/approve",
        headers=admin_user["auth_headers"],
    )
    assert r.status_code in (200, 201), f"approve moderation failed: {r.text}"


async def _publish_event(http: httpx.AsyncClient, event_id: str, organizer: dict) -> None:
    r = await http.post(
        f"{GATEWAY}/api/v1/events/{event_id}/publish",
        headers=organizer["auth_headers"],
    )
    assert r.status_code in (200, 201), f"publish failed: {r.text}"


# Баланс читаем/пишем напрямую в БД (раньше — через legacy /internal account).
async def _credit_balance(pg, account_id: uuid.UUID, amount: float) -> None:
    await pg.execute(
        "UPDATE accounts.profiles SET showcoin_balance = showcoin_balance + $1 WHERE account_id = $2",
        Decimal(str(amount)), account_id,
    )


async def _get_showcoin_balance(pg, account_id: uuid.UUID) -> float:
    val = await pg.fetchval(
        "SELECT showcoin_balance FROM accounts.profiles WHERE account_id = $1", account_id
    )
    return float(val)


# ─── Сквозной флоу ───────────────────────────────────────────────────────────

class TestFullPlatformFlow:
    async def test_registration_to_ticket_purchase(self, http, pg, redis_client, admin_user):
        """
        Полный флоу: регистрация → организатор → событие → модерация → публикация →
        покупка билета. Проверяем баланс, билет в БД, транзакцию и количество слотов.
        """
        # ── 1. Регистрация и активация двух пользователей ──────────────────
        buyer    = await _register_and_activate(pg, redis_client, GATEWAY)
        org_user = await _register_and_activate(pg, redis_client, GATEWAY)

        try:
            # ── 2. Организатор: подать заявку и получить одобрение ─────────
            organizer = await _become_organizer(http, org_user, admin_user)

            # ── 3. Создать событие ─────────────────────────────────────────
            event = await _create_event(http, organizer)
            event_id = event["id"]
            assert event["tickets_total"] == 5
            assert float(event["ticket_price"]) == 150.0

            # ── 4. Одобрить модерацию (администратор) ─────────────────────
            await _approve_moderation(http, event_id, admin_user)

            # ── 5. Опубликовать (организатор) ──────────────────────────────
            await _publish_event(http, event_id, organizer)

            # Проверяем статус события
            r = await http.get(f"{GATEWAY}/api/v1/events/{event_id}")
            assert r.status_code == 200
            assert r.json()["status"] == "published"

            # ── 6. Пополнить баланс покупателю ────────────────────────────
            await _credit_balance(pg, buyer["account_id"], 500.0)
            balance_before = await _get_showcoin_balance(pg, buyer["account_id"])
            assert balance_before >= 500.0

            # ── 7. Купить билет ────────────────────────────────────────────
            r = await http.post(
                f"{GATEWAY}/api/v1/tickets",
                json={"event_id": event_id, "currency": "showcoin"},
                headers=buyer["auth_headers"],
            )
            assert r.status_code in (200, 201), f"purchase failed: {r.text}"
            ticket = r.json()
            assert ticket["event_id"] == event_id

            # ── 8. Баланс списан ───────────────────────────────────────────
            balance_after = await _get_showcoin_balance(pg, buyer["account_id"])
            assert balance_after == balance_before - 150.0

            # ── 9. Билет в БД ──────────────────────────────────────────────
            ticket_id = await pg.fetchval(
                "SELECT id FROM tickets.tickets WHERE account_id = $1 AND event_id = $2::uuid",
                buyer["account_id"], event_id,
            )
            assert ticket_id is not None

            # ── 10. Транзакция записана в finance-service ──────────────────
            tx = await pg.fetchrow(
                "SELECT amount, direction FROM finance.transactions WHERE account_id = $1",
                buyer["account_id"],
            )
            assert tx is not None
            assert float(tx["amount"]) == 150.0
            assert tx["direction"].lower() == "debit"

            # ── 11. Слот уменьшился ────────────────────────────────────────
            slots_left = await pg.fetchval(
                "SELECT tickets_left FROM events.events WHERE id = $1::uuid", event_id
            )
            assert slots_left == 4

        finally:
            # Чистим оба тестовых пользователя
            for u in (buyer, org_user):
                await pg.execute("DELETE FROM tickets.tickets      WHERE account_id = $1", u["account_id"])
                await pg.execute("DELETE FROM finance.transactions WHERE account_id = $1", u["account_id"])
                await pg.execute(
                    "DELETE FROM events.events WHERE organizer_id IN "
                    "(SELECT id FROM accounts.organizers WHERE account_id = $1)",
                    u["account_id"],
                )
                await pg.execute("DELETE FROM admin.organizer_requests WHERE account_id = $1", u["account_id"])
                await pg.execute("DELETE FROM accounts.organizers  WHERE account_id = $1", u["account_id"])
                await pg.execute("DELETE FROM accounts.profiles    WHERE account_id = $1", u["account_id"])
                await pg.execute("DELETE FROM auth.credentials     WHERE id = $1", u["credential_id"])

    async def test_organizer_can_see_own_events(self, http, pg, redis_client, admin_user):
        """GET /api/v1/events/my возвращает события организатора (проверяем gateway fix)."""
        org_user = await _register_and_activate(pg, redis_client, GATEWAY)
        try:
            organizer = await _become_organizer(http, org_user, admin_user)
            event = await _create_event(http, organizer)

            r = await http.get(
                f"{GATEWAY}/api/v1/events/my",
                headers=organizer["auth_headers"],
            )
            assert r.status_code == 200, f"GET /events/my failed: {r.text}"
            ids = [e["id"] for e in r.json()]
            assert event["id"] in ids
        finally:
            await pg.execute(
                "DELETE FROM events.events WHERE organizer_id IN "
                "(SELECT id FROM accounts.organizers WHERE account_id = $1)",
                org_user["account_id"],
            )
            await pg.execute("DELETE FROM admin.organizer_requests WHERE account_id = $1", org_user["account_id"])
            await pg.execute("DELETE FROM accounts.organizers  WHERE account_id = $1", org_user["account_id"])
            await pg.execute("DELETE FROM accounts.profiles    WHERE account_id = $1", org_user["account_id"])
            await pg.execute("DELETE FROM auth.credentials     WHERE id = $1", org_user["credential_id"])

    async def test_refresh_token_works(self, http, pg, redis_client):
        """POST /api/v1/auth/refresh работает без access_token (проверяем gateway fix)."""
        user = await _register_and_activate(pg, redis_client, GATEWAY)
        try:
            # Получаем refresh_token через логин
            r = await http.post(
                f"{GATEWAY}/api/v1/auth/login",
                json={"email": user["email"], "password": user["password"]},
            )
            assert r.status_code == 200
            refresh_token = r.json().get("refresh_token")
            assert refresh_token, "refresh_token не вернулся при логине"

            # Рефреш: посылаем без Authorization
            r2 = await http.post(
                f"{GATEWAY}/api/v1/auth/refresh",
                json={"refresh_token": refresh_token},
            )
            assert r2.status_code == 200, f"refresh failed: {r2.text}"
            new_access = r2.json().get("access_token")
            assert new_access, "access_token не вернулся при рефреше"
        finally:
            await pg.execute("DELETE FROM accounts.profiles WHERE account_id = $1", user["account_id"])
            await pg.execute("DELETE FROM auth.credentials WHERE id = $1", user["credential_id"])


# ─── Негативные сценарии ──────────────────────────────────────────────────────

class TestEdgeCases:
    async def test_non_organizer_cannot_create_event(self, http, user):
        """Обычный пользователь (не организатор) получает 403 при создании события."""
        r = await http.post(
            f"{GATEWAY}/api/v1/events",
            json={
                "title":         "Forbidden Event",
                "description":   "Не должно создаться",
                "categories":    ["music"],
                "venue_address": "ул. Пушкина, 1",
                "city":          "Москва",
                "starts_at":     "2027-10-01T18:00:00",
                "ticket_price":  50.0,
                "tickets_total": 10,
                "poster_urls":   ["https://example.com/poster.jpg"],
            },
            headers=user["auth_headers"],
        )
        assert r.status_code in (403, 401), f"expected 403/401, got {r.status_code}: {r.text}"

    async def test_cannot_publish_without_moderation(self, http, pg, redis_client, admin_user):
        """Событие нельзя опубликовать без одобрения модерации."""
        org_user = await _register_and_activate(pg, redis_client, GATEWAY)
        try:
            organizer = await _become_organizer(http, org_user, admin_user)
            event = await _create_event(http, organizer)

            # Пытаемся опубликовать без одобрения — должно вернуть 409
            r = await http.post(
                f"{GATEWAY}/api/v1/events/{event['id']}/publish",
                headers=organizer["auth_headers"],
            )
            assert r.status_code in (409, 422), f"expected 409/422, got {r.status_code}: {r.text}"
        finally:
            await pg.execute(
                "DELETE FROM events.events WHERE organizer_id IN "
                "(SELECT id FROM accounts.organizers WHERE account_id = $1)",
                org_user["account_id"],
            )
            await pg.execute("DELETE FROM admin.organizer_requests WHERE account_id = $1", org_user["account_id"])
            await pg.execute("DELETE FROM accounts.organizers  WHERE account_id = $1", org_user["account_id"])
            await pg.execute("DELETE FROM accounts.profiles    WHERE account_id = $1", org_user["account_id"])
            await pg.execute("DELETE FROM auth.credentials     WHERE id = $1", org_user["credential_id"])

    async def test_insufficient_balance_returns_402_and_releases_slot(
        self, http, pg, redis_client, admin_user
    ):
        """
        Покупка при нулевом балансе → 402.
        Слот события должен вернуться (компенсирующий вызов саги).
        """
        org_user = await _register_and_activate(pg, redis_client, GATEWAY)
        buyer    = await _register_and_activate(pg, redis_client, GATEWAY)
        try:
            organizer = await _become_organizer(http, org_user, admin_user)
            event = await _create_event(http, organizer)
            await _approve_moderation(http, event["id"], admin_user)
            await _publish_event(http, event["id"], organizer)

            slots_before = await pg.fetchval(
                "SELECT tickets_left FROM events.events WHERE id = $1::uuid", event["id"]
            )

            # Покупаем без пополнения баланса
            r = await http.post(
                f"{GATEWAY}/api/v1/tickets",
                json={"event_id": event["id"], "currency": "showcoin"},
                headers=buyer["auth_headers"],
            )
            assert r.status_code == 402, f"expected 402, got {r.status_code}: {r.text}"

            # Слот должен вернуться
            slots_after = await pg.fetchval(
                "SELECT tickets_left FROM events.events WHERE id = $1::uuid", event["id"]
            )
            assert slots_after == slots_before, "слот не вернулся после 402"

            # Билет НЕ должен существовать
            ticket_id = await pg.fetchval(
                "SELECT id FROM tickets.tickets WHERE account_id = $1 AND event_id = $2::uuid",
                buyer["account_id"], event["id"],
            )
            assert ticket_id is None, "билет не должен быть создан при 402"
        finally:
            for u in (buyer, org_user):
                await pg.execute("DELETE FROM tickets.tickets      WHERE account_id = $1", u["account_id"])
                await pg.execute("DELETE FROM finance.transactions WHERE account_id = $1", u["account_id"])
                await pg.execute(
                    "DELETE FROM events.events WHERE organizer_id IN "
                    "(SELECT id FROM accounts.organizers WHERE account_id = $1)",
                    u["account_id"],
                )
                await pg.execute("DELETE FROM admin.organizer_requests WHERE account_id = $1", u["account_id"])
                await pg.execute("DELETE FROM accounts.organizers  WHERE account_id = $1", u["account_id"])
                await pg.execute("DELETE FROM accounts.profiles    WHERE account_id = $1", u["account_id"])
                await pg.execute("DELETE FROM auth.credentials     WHERE id = $1", u["credential_id"])

    async def test_unauthenticated_purchase_returns_401(self, http, pg, redis_client, admin_user):
        """Покупка без токена → 401."""
        org_user = await _register_and_activate(pg, redis_client, GATEWAY)
        try:
            organizer = await _become_organizer(http, org_user, admin_user)
            event = await _create_event(http, organizer)
            await _approve_moderation(http, event["id"], admin_user)
            await _publish_event(http, event["id"], organizer)

            r = await http.post(
                f"{GATEWAY}/api/v1/tickets",
                json={"event_id": event["id"], "currency": "showcoin"},
            )
            assert r.status_code == 401
        finally:
            await pg.execute(
                "DELETE FROM events.events WHERE organizer_id IN "
                "(SELECT id FROM accounts.organizers WHERE account_id = $1)",
                org_user["account_id"],
            )
            await pg.execute("DELETE FROM admin.organizer_requests WHERE account_id = $1", org_user["account_id"])
            await pg.execute("DELETE FROM accounts.organizers  WHERE account_id = $1", org_user["account_id"])
            await pg.execute("DELETE FROM accounts.profiles    WHERE account_id = $1", org_user["account_id"])
            await pg.execute("DELETE FROM auth.credentials     WHERE id = $1", org_user["credential_id"])

    async def test_username_taken_registration_fails(self, http, user):
        """Регистрация с уже занятым username возвращает 409."""
        r = await http.post(
            f"{GATEWAY}/api/v1/auth/register",
            json={
                "email":            f"other_{uuid.uuid4().hex[:8]}@test.show2go",
                "password":         "E2eTest1234!",
                "password_confirm": "E2eTest1234!",
                "first_name":       "Дубль",
                "last_name":        "Юзер",
                "username":         user["username"],  # занятый username
                "gender":           "m",
            },
        )
        assert r.status_code in (409, 422), f"expected 409/422, got {r.status_code}: {r.text}"
