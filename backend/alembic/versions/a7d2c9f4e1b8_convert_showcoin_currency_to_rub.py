"""convert showcoin currency to rub (billing moved to direct ruble payment)

Revision ID: a7d2c9f4e1b8
Revises: f1a3b2c4d5e6
Create Date: 2026-07-14

ShowCoin как валюта убран: билеты оплачиваются рублями напрямую. Существующие
записи с currency 'showcoin'/'showcoins' переводим в 'rub' одним запросом.
Колонки currency — VARCHAR (finance) / String (tickets), нативных enum в БД нет,
поэтому миграция чисто data-only.
"""

from typing import Union

from alembic import op

revision: str = "a7d2c9f4e1b8"
down_revision: Union[str, None] = "f1a3b2c4d5e6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("UPDATE tickets.tickets SET currency = 'rub' WHERE currency = 'showcoin'")
    op.execute("UPDATE finance.transactions SET currency = 'rub' WHERE currency = 'showcoins'")


def downgrade() -> None:
    # Обратная конвертация невозможна без потери данных (какие 'rub' были изначально
    # showcoin — неизвестно), поэтому откат — no-op.
    pass
