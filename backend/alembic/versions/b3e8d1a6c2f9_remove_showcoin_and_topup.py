"""remove showcoin balance and topup flow

Revision ID: b3e8d1a6c2f9
Revises: a7d2c9f4e1b8
Create Date: 2026-07-14

ShowCoin как валюта/баланс полностью убран, а вместе с ним — флоу пополнения
кошелька (topup). Остаётся только ShowCash (кэшбэк). Билеты оплачиваются рублями
напрямую.

upgrade:
  * accounts.profiles — удаляем колонку showcoin_balance;
  * finance.topup_requests — удаляем таблицу целиком.

downgrade — best-effort: воссоздаёт колонку и таблицу с исходной структурой,
но данные восстановить невозможно.
"""

from typing import Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "b3e8d1a6c2f9"
down_revision: Union[str, None] = "a7d2c9f4e1b8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_column("profiles", "showcoin_balance", schema="accounts")
    op.drop_table("topup_requests", schema="finance")


def downgrade() -> None:
    op.add_column(
        "profiles",
        sa.Column(
            "showcoin_balance",
            sa.Numeric(precision=18, scale=2),
            nullable=False,
            server_default=sa.text("0"),
        ),
        schema="accounts",
    )
    op.create_table(
        "topup_requests",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("account_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("amount", sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("gateway", sa.String(length=50), nullable=False),
        sa.Column("gateway_payment_id", sa.String(length=255), nullable=True),
        sa.Column("payment_url", sa.Text(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        schema="finance",
    )
    op.create_index(
        "ix_finance_topup_requests_account_id",
        "topup_requests",
        ["account_id"],
        schema="finance",
    )
