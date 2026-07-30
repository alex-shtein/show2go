"""add consent fields to auth.credentials

Revision ID: a1f4c7e9b2d3
Revises: d7ca6567ec52
Create Date: 2026-06-08

Фиксация согласия пользователя на юридические документы при регистрации:
когда (consented_at) и на какие версии (terms_version, privacy_version).
"""

from typing import Union

import sqlalchemy as sa
from alembic import op

revision: str = "a1f4c7e9b2d3"
down_revision: Union[str, None] = "d7ca6567ec52"
branch_labels: Union[str, None] = None
depends_on: Union[str, None] = None


def upgrade() -> None:
    op.add_column(
        "credentials",
        sa.Column("consented_at", sa.DateTime(timezone=True), nullable=True),
        schema="auth",
    )
    op.add_column(
        "credentials",
        sa.Column("terms_version", sa.String(length=20), nullable=True),
        schema="auth",
    )
    op.add_column(
        "credentials",
        sa.Column("privacy_version", sa.String(length=20), nullable=True),
        schema="auth",
    )


def downgrade() -> None:
    op.drop_column("credentials", "privacy_version", schema="auth")
    op.drop_column("credentials", "terms_version", schema="auth")
    op.drop_column("credentials", "consented_at", schema="auth")
