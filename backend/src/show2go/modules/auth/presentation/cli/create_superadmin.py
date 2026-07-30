"""CLI создания суперадмина. Запуск: python -m src.presentation.cli.create_superadmin <email>"""

import asyncio
import os
import sys

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from show2go.modules.auth.infrastructure.db.models.credential import CredentialModel


async def main() -> None:
    if len(sys.argv) < 2 or not sys.argv[1].strip():
        print("Использование: python -m src.presentation.cli.create_superadmin <email>")
        sys.exit(1)

    email = sys.argv[1].strip()

    postgres_host = os.environ.get("POSTGRES_HOST", "localhost")
    postgres_port = os.environ.get("POSTGRES_PORT", "5432")
    postgres_db = os.environ.get("POSTGRES_DB", "show2go")
    postgres_user = os.environ.get("POSTGRES_USER", "show2go_user")
    postgres_password = os.environ.get("POSTGRES_PASSWORD", "show2go_password")

    url = f"postgresql+asyncpg://{postgres_user}:{postgres_password}@{postgres_host}:{postgres_port}/{postgres_db}"
    engine = create_async_engine(url)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async with session_factory() as session:
        result = await session.execute(
            select(CredentialModel).where(CredentialModel.role == "superadmin")
        )
        existing = result.scalar_one_or_none()
        if existing is not None:
            print(f"WARN: суперадмин уже существует ({existing.email}). Продолжить? [y/N]", end=" ")
            answer = input().strip().lower()
            if answer != "y":
                print("Отменено.")
                await engine.dispose()
                return

        result = await session.execute(
            select(CredentialModel).where(CredentialModel.email == email)
        )
        credential = result.scalar_one_or_none()
        if credential is None:
            print(f"ERROR: Аккаунт с email {email!r} не найден. Сначала зарегистрируйтесь.")
            await engine.dispose()
            sys.exit(1)

        await session.execute(
            update(CredentialModel)
            .where(CredentialModel.email == email)
            .values(role="superadmin", is_active=True, is_banned=False)
        )
        await session.commit()
        print(f"OK: {email} → superadmin")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
