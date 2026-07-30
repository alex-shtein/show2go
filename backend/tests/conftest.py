"""Общие фикстуры интеграционных тестов монолита.

Поднимает тестовый postgres из docker-compose.test.yml (сервис postgres-test,
порт 5433, БД show2go_test), сбрасывает схему если БД не пуста, накатывает
единый Alembic. Интеграционные тесты работают с репозиториями/UoW напрямую
через одну сессию — сервисы не нужны.

Фикстуры не autouse: их тянут только тесты, запрашивающие session_factory/uow,
поэтому юнит-тесты выполняются без docker.
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

_BACKEND_ROOT = Path(__file__).parent.parent          # backend/
_REPO_ROOT = _BACKEND_ROOT.parent                     # корень репо
_TEST_COMPOSE = _REPO_ROOT / "infra" / "docker-compose.test.yml"

_TEST_DB_ENV = {
    "POSTGRES_HOST": "localhost",
    "POSTGRES_PORT": "5433",
    "POSTGRES_USER": "show2go",
    "POSTGRES_PASSWORD": "show2go",
    "POSTGRES_DB": "show2go_test",
}

_RESET_SQL = (
    "DROP SCHEMA IF EXISTS auth,accounts,events,finance,tickets,admin CASCADE; "
    "DROP TABLE IF EXISTS public.alembic_version;"
)


def _db_url() -> str:
    e = _TEST_DB_ENV
    return (
        f"postgresql+asyncpg://{e['POSTGRES_USER']}:{e['POSTGRES_PASSWORD']}"
        f"@{e['POSTGRES_HOST']}:{e['POSTGRES_PORT']}/{e['POSTGRES_DB']}"
    )


def _compose(*args: str) -> None:
    subprocess.run(["docker", "compose", "-f", str(_TEST_COMPOSE), *args], check=True)


def _run_migrations() -> None:
    env = {**os.environ, **_TEST_DB_ENV, "PYTHONPATH": "src"}
    env.pop("VIRTUAL_ENV", None)
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=_BACKEND_ROOT, env=env, check=True,
    )


@pytest.fixture(scope="session")
def test_database():
    """Тестовый postgres: поднять, очистить схему если не пуста, накатить Alembic."""
    _compose("up", "-d", "--wait", "postgres-test")
    os.environ.update(_TEST_DB_ENV)
    # «Очищай БД если не пуста» — гарантируем чистую схему перед миграциями.
    _compose("exec", "-T", "postgres-test", "psql", "-U", "show2go", "-d", "show2go_test", "-c", _RESET_SQL)
    _run_migrations()
    yield
    # Контейнер не гасим — повторные прогоны быстрее.


@pytest.fixture(scope="session")
async def engine(test_database):
    _engine = create_async_engine(_db_url(), echo=False, poolclass=NullPool)
    yield _engine
    await _engine.dispose()


@pytest.fixture(scope="session")
def session_factory(engine):
    return async_sessionmaker(engine, expire_on_commit=False)
