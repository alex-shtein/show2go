"""add tier_id and tier_name to tickets.tickets

Revision ID: f1a3b2c4d5e6
Revises: e5f9a2b3c1d4
Create Date: 2026-07-01

Добавляет tier_id и tier_name (снимок названия тарифа на момент покупки)
в таблицу tickets.tickets. Nullable — у существующих билетов тарифа нет.
"""

from typing import Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

revision: str = "f1a3b2c4d5e6"
down_revision: Union[str, None] = "e5f9a2b3c1d4"
branch_labels: Union[str, None] = None
depends_on: Union[str, None] = None


def upgrade() -> None:
    op.add_column(
        "tickets",
        sa.Column("tier_id", PG_UUID(as_uuid=True), nullable=True),
        schema="tickets",
    )
    op.add_column(
        "tickets",
        sa.Column("tier_name", sa.String(100), nullable=True),
        schema="tickets",
    )


def downgrade() -> None:
    op.drop_column("tickets", "tier_name", schema="tickets")
    op.drop_column("tickets", "tier_id", schema="tickets")
