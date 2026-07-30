"""add finance.payment_orders deferred-cashback columns

Отложенный кэшбэк: начисляется через N дней после starts_at события, не сразу.
- event_starts_at    — дата события (снапшот, для расчёта срока начисления)
- cashback_credited_at — момент начисления кэшбэка (NULL = ещё не начислен)

Backfill: существующим заказам кэшбэк уже был начислен сразу (старая логика) —
ставим cashback_credited_at = created_at, чтобы фоновый джоб их не тронул.

Revision ID: b7d3e8f1a9c2
Revises: a3f9c1d2e4b5
Create Date: 2026-07-29
"""

from typing import Union

import sqlalchemy as sa
from alembic import op

revision: str = "b7d3e8f1a9c2"
down_revision: Union[str, None] = "a3f9c1d2e4b5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "payment_orders",
        sa.Column("event_starts_at", sa.DateTime(timezone=True), nullable=True),
        schema="finance",
    )
    op.add_column(
        "payment_orders",
        sa.Column("cashback_credited_at", sa.DateTime(timezone=True), nullable=True),
        schema="finance",
    )
    # существующие заказы уже получили кэшбэк сразу — помечаем, чтобы джоб их пропустил
    op.execute(
        "UPDATE finance.payment_orders SET cashback_credited_at = created_at "
        "WHERE cashback_credited_at IS NULL"
    )


def downgrade() -> None:
    op.drop_column("payment_orders", "cashback_credited_at", schema="finance")
    op.drop_column("payment_orders", "event_starts_at", schema="finance")
