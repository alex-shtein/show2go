"""E2E-тесты: фикстуры для работы с живым стеком docker compose.

Требования:
  make up                 — стек запущен
  docker-compose.override.yml — порты пробрашены наружу (postgres, redis, все сервисы)
"""

import json
import os
import uuid

import asyncpg
import httpx
import pytest
import redis.asyncio as aioredis
from passlib.context import CryptContext


_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ─── Адреса ──────────────────────────────────────────────────────────────────
# Монолит — всё за одним адресом. Дефолты под тестовый стек
# infra/docker-compose.test.yml (backend:8000, postgres-test:5433/show2go_test,
# redis-test:6380). Переопределяется env.
GATEWAY = os.getenv("GATEWAY_URL", "http://localhost:8000")

PG_DSN = os.getenv(
    "E2E_PG_DSN",
    "postgresql://show2go:show2go@localhost:5433/show2go_test",
)

REDIS_URL = os.getenv("E2E_REDIS_URL", "redis://localhost:6380/0")


# ─── Соединение с PostgreSQL ──────────────────────────────────────────────────
@pytest.fixture(scope="session")
async def pg():
    conn = await asyncpg.connect(PG_DSN)
    yield conn
    await conn.close()


# ─── Соединение с Redis ───────────────────────────────────────────────────────
@pytest.fixture(scope="session")
async def redis_client():
    client = aioredis.from_url(REDIS_URL, decode_responses=True)
    yield client
    await client.aclose()


# ─── Вспомогательные функции ──────────────────────────────────────────────────
async def _register_and_activate(pg, redis_client, gateway: str) -> dict:
    """Создаёт пользователя минуя SMTP: пишет pending_registration в Redis напрямую,
    затем верифицирует через /verify-code и логинится."""
    uid      = uuid.uuid4().hex[:8]
    email    = f"e2e_{uid}@test.show2go"
    password = "E2eTest1234!"
    username = f"e2e_{uid}"
    code     = "000000"

    # Пишем pending_registration прямо в Redis — так же, как это делает auth-service
    payload = {
        "email":           email,
        "hashed_password": _pwd_context.hash(password),
        "username":        username,
        "first_name":      "Тест",
        "last_name":       "Пользователь",
        "gender":          "m",
        "birth_date":      None,
        "code":            code,
    }
    await redis_client.set(
        f"pending_registration:{email}",
        json.dumps(payload),
        ex=3600,
    )

    async with httpx.AsyncClient() as c:
        r = await c.post(
            f"{gateway}/api/v1/auth/verify-code",
            json={"email": email, "code": code},
            timeout=15,
        )
        assert r.status_code in (200, 201, 202), f"verify-code failed: {r.text}"

        r = await c.post(
            f"{gateway}/api/v1/auth/login",
            json={"email": email, "password": password},
            timeout=15,
        )
        assert r.status_code == 200, f"login failed: {r.text}"
        token = r.json()["access_token"]

    credential_id = await pg.fetchval(
        "SELECT id FROM auth.credentials WHERE email = $1", email
    )
    assert credential_id, "credential не создан после верификации"

    account_id = await pg.fetchval(
        "SELECT account_id FROM accounts.profiles WHERE email = $1", email
    )

    return {
        "credential_id": credential_id,
        "account_id":    account_id,
        "email":         email,
        "username":      username,
        "password":      password,
        "token":         token,
        "auth_headers":  {"Authorization": f"Bearer {token}"},
    }


async def _cleanup_user(pg, user: dict) -> None:
    aid = user["account_id"]
    cid = user["credential_id"]
    await pg.execute("DELETE FROM tickets.tickets      WHERE account_id   = $1", aid)
    await pg.execute("DELETE FROM finance.transactions WHERE account_id   = $1", aid)
    await pg.execute("DELETE FROM admin.organizer_requests WHERE account_id = $1", aid)
    await pg.execute("DELETE FROM accounts.organizers  WHERE account_id   = $1", aid)
    await pg.execute("DELETE FROM accounts.profiles    WHERE account_id   = $1", aid)
    await pg.execute("DELETE FROM auth.credentials     WHERE id           = $1", cid)


# ─── Фикстуры пользователей ───────────────────────────────────────────────────
@pytest.fixture
async def user(pg, redis_client):
    """Обычный верифицированный пользователь."""
    data = await _register_and_activate(pg, redis_client, GATEWAY)
    yield data
    await _cleanup_user(pg, data)


@pytest.fixture(scope="session")
async def admin_user(pg, redis_client):
    """Администратор — создаётся один раз на сессию."""
    data = await _register_and_activate(pg, redis_client, GATEWAY)
    await pg.execute(
        "UPDATE auth.credentials SET role = 'admin' WHERE id = $1", data["credential_id"]
    )
    # Перелогиниться, чтобы токен содержал role=admin
    async with httpx.AsyncClient() as c:
        r = await c.post(
            f"{GATEWAY}/api/v1/auth/login",
            json={"email": data["email"], "password": data["password"]},
            timeout=15,
        )
        assert r.status_code == 200
        data["token"] = r.json()["access_token"]
        data["auth_headers"] = {"Authorization": f"Bearer {data['token']}"}
    yield data
    await _cleanup_user(pg, data)


@pytest.fixture
async def http():
    async with httpx.AsyncClient(timeout=15) as c:
        yield c
