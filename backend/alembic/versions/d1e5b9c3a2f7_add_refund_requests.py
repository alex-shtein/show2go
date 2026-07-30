"""add tickets.refund_requests + is_refunded на tickets (возвраты, этап А2)

Revision ID: d1e5b9c3a2f7
Revises: c9f4e2a7d1b3
Create Date: 2026-07-15
"""

from typing import Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID

revision: str = "d1e5b9c3a2f7"
down_revision: Union[str, None] = "c9f4e2a7d1b3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "tickets",
        sa.Column("is_refunded", sa.Boolean(), nullable=False, server_default="false"),
        schema="tickets",
    )
    op.add_column(
        "tickets",
        sa.Column("refunded_at", sa.DateTime(timezone=True), nullable=True),
        schema="tickets",
    )
    op.create_table(
        "refund_requests",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("ticket_id", UUID(as_uuid=True), nullable=False),
        sa.Column("account_id", UUID(as_uuid=True), nullable=False),
        sa.Column("amount_rub", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="new"),
        sa.Column("admin_comment", sa.Text(), nullable=True),
        sa.Column("event_title", sa.String(200), nullable=True),
        sa.Column("buyer_email", sa.String(255), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        schema="tickets",
    )
    op.create_index("ix_tickets_refund_requests_status", "refund_requests", ["status"], schema="tickets")
    op.create_index("ix_tickets_refund_requests_account_id", "refund_requests", ["account_id"], schema="tickets")
    op.create_index("ix_tickets_refund_requests_ticket_id", "refund_requests", ["ticket_id"], schema="tickets")


def downgrade() -> None:
    op.drop_table("refund_requests", schema="tickets")
    op.drop_column("tickets", "refunded_at", schema="tickets")
    op.drop_column("tickets", "is_refunded", schema="tickets")
