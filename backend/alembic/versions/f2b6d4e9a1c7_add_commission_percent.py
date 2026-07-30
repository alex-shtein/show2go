"""Процент комиссии площадки в настройках платформы (этап В).

Комиссия Show2Go от полной цены билета — раньше константа 7% в коде,
теперь настройка платформы. Дефолт 7.

Revision ID: f2b6d4e9a1c7
Revises: e7a3f1c8b5d2
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "f2b6d4e9a1c7"
down_revision: Union[str, None] = "e7a3f1c8b5d2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "platform_settings",
        sa.Column("commission_percent", sa.Integer(), nullable=False, server_default="7"),
        schema="events",
    )


def downgrade() -> None:
    op.drop_column("platform_settings", "commission_percent", schema="events")
