"""add finance.payment_orders (эквайринг Альфа-Банк: наш externalId ↔ orderId банка)

Revision ID: c9f4e2a7d1b3
Revises: b3e8d1a6c2f9
Create Date: 2026-07-15
"""

from typing import Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision: str = "c9f4e2a7d1b3"
down_revision: Union[str, None] = "b3e8d1a6c2f9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "payment_orders",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("account_id", UUID(as_uuid=True), nullable=False),
        sa.Column("event_id", UUID(as_uuid=True), nullable=False),
        sa.Column("tier_id", UUID(as_uuid=True), nullable=False),
        sa.Column("amount_rub", sa.Numeric(18, 2), nullable=False),
        sa.Column("showcash_applied", sa.Numeric(18, 2), nullable=False),
        sa.Column("event_title", sa.String(200), nullable=False),
        sa.Column("tier_name", sa.String(100), nullable=False),
        sa.Column("cashback_percent", sa.Numeric(5, 2), nullable=False, server_default="0"),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("bank_order_id", sa.String(100), nullable=True),
        sa.Column("ticket_id", UUID(as_uuid=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        schema="finance",
    )
    op.create_index("ix_finance_payment_orders_account_id", "payment_orders", ["account_id"], schema="finance")
    op.create_index("ix_finance_payment_orders_status", "payment_orders", ["status"], schema="finance")
    op.create_index("ix_finance_payment_orders_expires_at", "payment_orders", ["expires_at"], schema="finance")


def downgrade() -> None:
    op.drop_table("payment_orders", schema="finance")
