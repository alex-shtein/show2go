"""Интеграционные фикстуры модуля admin (engine/session_factory — из общего conftest)."""

import pytest
from sqlalchemy import text

from show2go.modules.admin.infrastructure.db.uow import SqlAlchemyUnitOfWork


@pytest.fixture
async def uow(session_factory):
    session = session_factory()
    try:
        yield SqlAlchemyUnitOfWork(session)
    finally:
        await session.close()


@pytest.fixture(autouse=True)
async def clean_tables(session_factory):
    s = session_factory()
    try:
        await s.execute(text("TRUNCATE TABLE admin.organizer_requests RESTART IDENTITY CASCADE"))
        await s.commit()
    finally:
        await s.close()
    yield
