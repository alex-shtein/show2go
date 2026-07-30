"""add ticket_tiers table and migrate existing events

Revision ID: e5f9a2b3c1d4
Revises: a1f4c7e9b2d3
Create Date: 2026-07-01

Добавляет таблицу events.ticket_tiers (тарифы билетов на событие).
Существующие события получают дефолтный тариф «Стандарт» из текущих
ticket_price / tickets_total / tickets_left. После переноса данных
колонки ticket_price, tickets_total, tickets_left из events удаляются.
"""

from typing import Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

revision: str = "e5f9a2b3c1d4"
down_revision: Union[str, None] = "c3a8f1e6b9d2"
branch_labels: Union[str, None] = None
depends_on: Union[str, None] = None


def upgrade() -> None:
    op.create_table(
        "ticket_tiers",
        sa.Column("id", PG_UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "event_id",
            PG_UUID(as_uuid=True),
            sa.ForeignKey("events.events.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("price", sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column("total", sa.Integer(), nullable=False),
        sa.Column("left", sa.Integer(), nullable=False),
        sa.Column("is_open", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        schema="events",
    )
    op.create_index(
        "ix_ticket_tiers_event_id",
        "ticket_tiers",
        ["event_id"],
        schema="events",
    )

    # Переносим данные: создаём дефолтный тариф «Стандарт» для каждого события
    op.execute(
        sa.text("""
            INSERT INTO events.ticket_tiers (id, event_id, name, description, price, total, "left", is_open, created_at)
            SELECT
                gen_random_uuid(),
                id,
                'Стандарт',
                '',
                ticket_price,
                tickets_total,
                tickets_left,
                true,
                now()
            FROM events.events
        """)
    )

    # Убираем старые поля из events
    op.drop_column("events", "ticket_price", schema="events")
    op.drop_column("events", "tickets_total", schema="events")
    op.drop_column("events", "tickets_left", schema="events")


def downgrade() -> None:
    op.add_column(
        "events",
        sa.Column("ticket_price", sa.Numeric(precision=18, scale=2), nullable=True),
        schema="events",
    )
    op.add_column(
        "events",
        sa.Column("tickets_total", sa.Integer(), nullable=True),
        schema="events",
    )
    op.add_column(
        "events",
        sa.Column("tickets_left", sa.Integer(), nullable=True),
        schema="events",
    )

    # Восстанавливаем агрегаты из первого тарифа каждого события
    op.execute(
        sa.text("""
            UPDATE events.events e
            SET
                ticket_price = t.price,
                tickets_total = t.total,
                tickets_left = t."left"
            FROM (
                SELECT DISTINCT ON (event_id) event_id, price, total, "left"
                FROM events.ticket_tiers
                ORDER BY event_id, created_at
            ) t
            WHERE e.id = t.event_id
        """)
    )

    op.alter_column("events", "ticket_price", nullable=False, schema="events")
    op.alter_column("events", "tickets_total", nullable=False, schema="events")
    op.alter_column("events", "tickets_left", nullable=False, schema="events")

    op.drop_index("ix_ticket_tiers_event_id", table_name="ticket_tiers", schema="events")
    op.drop_table("ticket_tiers", schema="events")
