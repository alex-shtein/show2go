"""Единый Alembic environment модульного монолита show2go.

Один env на все модули: создаёт схемы, мигрирует все metadata, одна
version-таблица в public.
"""

import asyncio
import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool, text
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from show2go.config.metadata import ALL_METADATA, SCHEMAS

config = context.config

_host = os.environ.get("POSTGRES_HOST", "localhost")
_port = os.environ.get("POSTGRES_PORT", "5432")
_user = os.environ.get("POSTGRES_USER", "show2go")
_password = os.environ.get("POSTGRES_PASSWORD", "show2go")
_db = os.environ.get("POSTGRES_DB", "show2go")
config.set_main_option(
    "sqlalchemy.url",
    f"postgresql+asyncpg://{_user}:{_password}@{_host}:{_port}/{_db}",
)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = ALL_METADATA


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        include_schemas=True,
        version_table="alembic_version",
        version_table_schema="public",
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        for schema in SCHEMAS:
            await connection.execute(text(f"CREATE SCHEMA IF NOT EXISTS {schema}"))
        await connection.commit()
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        include_schemas=True,
    )
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
