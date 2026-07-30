"""E2E: сага покупки билета.

Покрывает межсервисное взаимодействие:
  ticket-service → event-service   (reserve-slot / release-slot)
  ticket-service → account-service (deduct balance)
  ticket-service → finance-service (transaction)
"""

import uuid
from decimal import Decimal

import httpx
import pytest

from tests.e2e.conftest import GATEWAY


# ─── Хелперы ─────────────────────────────────────────────────────────────────
# Баланс читаем/пишем напрямую в БД (раньше — через legacy /internal account).
async def _credit_balance(pg, account_id: uuid.UUID, amount: float) -> None:
    await pg.execute(
        "UPDATE accounts.profiles SET showcoin_balance = showcoin_balance + $1 WHERE account_id = $2",
        Decimal(str(amount)), account_id,
    )


async def _get_balance(pg, account_id: uuid.UUID) -> float:
    val = await pg.fetchval(
        "SELECT showcoin_balance FROM accounts.profiles WHERE account_id = $1", account_id
    )
    return float(val)


async def _create_event(http: httpx.AsyncClient, organizer_user: dict) -> dict:
    r = await http.post(
        f"{GATEWAY}/api/v1/events",
        json={
            "title":         "E2E Concert",
            "description":   "Test event for E2E",
            "categories":    ["music"],
            "venue_address": "Красная площадь, 1",
            "city":          "Москва",
            "starts_at":     "2027-06-01T18:00:00",
            "ticket_price":  100.0,
            "tickets_total": 10,
            "poster_urls":   ["https://example.com/poster.jpg"],
        },
        headers=organizer_user["auth_headers"],
    )
    assert r.status_code in (200, 201), f"create event failed: {r.text}"
    return r.json()


async def _approve_and_publish(
    http: httpx.AsyncClient, event_id: str, organizer_user: dict, admin_user: dict
) -> None:
    r = await http.post(
        f"{GATEWAY}/api/v1/admin/events/{event_id}/approve",
        headers=admin_user["auth_headers"],
    )
    assert r.status_code in (200, 201), f"approve moderation failed: {r.text}"

    r = await http.post(
        f"{GATEWAY}/api/v1/events/{event_id}/publish",
        headers=organizer_user["auth_headers"],
    )
    assert r.status_code in (200, 201), f"publish failed: {r.text}"


# ─── Тесты ───────────────────────────────────────────────────────────────────
class TestPurchaseSaga:
    async def test_successful_purchase(self, http, user, organizer_user, admin_user, pg):
        """Успешная покупка: баланс списан, билет создан, транзакция записана, слот уменьшен."""
        event = await _create_event(http, organizer_user)
        event_id = event["id"]
        await _approve_and_publish(http, event_id, organizer_user, admin_user)

        await _credit_balance(pg, user["account_id"], 500.0)
        balance_before = await _get_balance(pg, user["account_id"])

        r = await http.post(
            f"{GATEWAY}/api/v1/tickets",
            json={"event_id": event_id, "currency": "showcoin"},
            headers=user["auth_headers"],
        )
        assert r.status_code in (200, 201), f"purchase failed: {r.text}"
        ticket = r.json()
        assert ticket["event_id"] == event_id

        balance_after = await _get_balance(pg, user["account_id"])
        assert balance_after == balance_before - 100.0

        ticket_id = await pg.fetchval(
            "SELECT id FROM tickets.tickets WHERE account_id = $1 AND event_id = $2::uuid",
            user["account_id"], event_id,
        )
        assert ticket_id is not None

        tx = await pg.fetchrow(
            "SELECT * FROM finance.transactions WHERE account_id = $1",
            user["account_id"],
        )
        assert tx is not None
        assert float(tx["amount"]) == 100.0

        slots_left = await pg.fetchval(
            "SELECT tickets_left FROM events.events WHERE id = $1::uuid", event_id
        )
        assert slots_left == event["tickets_total"] - 1

    async def test_purchase_with_insufficient_balance(self, http, user, organizer_user, admin_user, pg):
        """Недостаточно средств: слот освобождается, баланс не меняется, 402."""
        event = await _create_event(http, organizer_user)
        await _approve_and_publish(http, event["id"], organizer_user, admin_user)

        balance_before = await _get_balance(pg, user["account_id"])

        r = await http.post(
            f"{GATEWAY}/api/v1/tickets",
            json={"event_id": event["id"], "currency": "showcoin"},
            headers=user["auth_headers"],
        )
        assert r.status_code == 402

        balance_after = await _get_balance(pg, user["account_id"])
        assert balance_after == balance_before

        slots_left = await pg.fetchval(
            "SELECT tickets_left FROM events.events WHERE id = $1::uuid", event["id"]
        )
        assert slots_left == event["tickets_total"]

    async def test_cannot_buy_ticket_without_auth(self, http, organizer_user, admin_user):
        """Неавторизованный запрос → 401."""
        event = await _create_event(http, organizer_user)
        await _approve_and_publish(http, event["id"], organizer_user, admin_user)

        r = await http.post(
            f"{GATEWAY}/api/v1/tickets",
            json={"event_id": event["id"], "currency": "showcoin"},
        )
        assert r.status_code == 401


@pytest.fixture
async def organizer_user(http, user, admin_user, pg):
    """Пользователь с одобренной заявкой организатора."""
    r = await http.post(
        f"{GATEWAY}/api/v1/organizers/requests",
        json={"brand_name": "E2E Org", "inn": "9999999999", "comment": "Test"},
        headers=user["auth_headers"],
    )
    assert r.status_code == 201
    req_id = r.json()["id"]

    r2 = await http.post(
        f"{GATEWAY}/api/v1/admin/organizer-requests/{req_id}/approve",
        headers=admin_user["auth_headers"],
    )
    assert r2.status_code == 201, f"approve failed: {r2.text}"

    # Перелогиниться — токен теперь содержит is_organizer=true
    r3 = await http.post(
        f"{GATEWAY}/api/v1/auth/login",
        json={"email": user["email"], "password": user["password"]},
    )
    assert r3.status_code == 200
    token = r3.json()["access_token"]
    user["token"] = token
    user["auth_headers"] = {"Authorization": f"Bearer {token}"}

    yield user

    await pg.execute(
        "DELETE FROM events.events WHERE organizer_id IN "
        "(SELECT id FROM accounts.organizers WHERE account_id = $1)",
        user["account_id"],
    )
