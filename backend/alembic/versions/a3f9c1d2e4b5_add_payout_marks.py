"""add tickets.payout_marks (отметка «выплачено», этап В)

Информационный флаг-памятка: менеджер вручную перевёл деньги организатору и
отмечает событие как выплаченное. Денежной логики нет.

Revision ID: a3f9c1d2e4b5
Revises: f2b6d4e9a1c7
Create Date: 2026-07-25
"""

from typing import Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision: str = "a3f9c1d2e4b5"
down_revision: Union[str, None] = "f2b6d4e9a1c7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "payout_marks",
        sa.Column("event_id", UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("paid_by", UUID(as_uuid=True), nullable=False),
        schema="tickets",
    )


def downgrade() -> None:
    op.drop_table("payout_marks", schema="tickets")
