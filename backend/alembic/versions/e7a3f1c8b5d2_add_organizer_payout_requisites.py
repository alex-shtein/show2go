"""Платёжные реквизиты организатора для выплат (этап В).

Реквизиты собираются в заявке (admin.organizer_requests) и при одобрении
копируются в профиль организатора (accounts.organizers) — оттуда их берёт
менеджер при ручном переводе из 1С/СБИС.

Все колонки nullable: заявки и организаторы, заведённые до этой миграции,
остаются валидными без реквизитов.

Revision ID: e7a3f1c8b5d2
Revises: d1e5b9c3a2f7
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "e7a3f1c8b5d2"
down_revision: Union[str, None] = "d1e5b9c3a2f7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_COLUMNS = (
    ("legal_name", sa.String(255)),          # наименование ЮЛ/ИП
    ("kpp", sa.String(9)),                    # КПП (у ИП/самозанятого нет)
    ("settlement_account", sa.String(20)),    # расчётный счёт
    ("bik", sa.String(9)),                    # БИК банка
    ("bank_name", sa.String(255)),            # название банка
)

_TABLES = (("organizer_requests", "admin"), ("organizers", "accounts"))


def upgrade() -> None:
    for table, schema in _TABLES:
        for name, type_ in _COLUMNS:
            op.add_column(table, sa.Column(name, type_, nullable=True), schema=schema)


def downgrade() -> None:
    for table, schema in _TABLES:
        for name, _ in _COLUMNS:
            op.drop_column(table, name, schema=schema)
