"""Интеграционные фикстуры модуля ticket (engine/session_factory — из общего conftest)."""

import pytest
from sqlalchemy import text

from show2go.modules.ticket.infrastructure.db.uow import SqlAlchemyUnitOfWork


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
        await s.execute(text("TRUNCATE TABLE tickets.scanner_links, tickets.tickets RESTART IDENTITY CASCADE"))
        await s.commit()
    finally:
        await s.close()
    yield
