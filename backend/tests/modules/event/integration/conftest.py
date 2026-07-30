"""Интеграционные фикстуры модуля event (engine/session_factory — из общего conftest)."""

import pytest
from sqlalchemy import text

from show2go.modules.event.infrastructure.db.uow import SqlAlchemyUoW


@pytest.fixture
async def uow(session_factory):
    session = session_factory()
    try:
        yield SqlAlchemyUoW(_session=session)
    finally:
        await session.close()


@pytest.fixture(autouse=True)
async def clean_tables(session_factory):
    s = session_factory()
    try:
        await s.execute(text("TRUNCATE TABLE events.ticket_tiers, events.events, events.favorites RESTART IDENTITY CASCADE"))
        await s.commit()
    finally:
        await s.close()
    yield
