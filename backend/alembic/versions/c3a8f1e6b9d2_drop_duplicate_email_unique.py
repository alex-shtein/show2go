"""drop duplicate unique constraint on auth.credentials.email

Revision ID: c3a8f1e6b9d2
Revises: a1f4c7e9b2d3
Create Date: 2026-06-20

На auth.credentials.email было два уникальных индекса: авто-constraint
credentials_email_key (из column unique=True) и именованный индекс
ix_auth_credentials_email. Оставляем индекс, лишний constraint удаляем.
"""

from typing import Union

from alembic import op

revision: str = "c3a8f1e6b9d2"
down_revision: Union[str, None] = "a1f4c7e9b2d3"
branch_labels: Union[str, None] = None
depends_on: Union[str, None] = None


def upgrade() -> None:
    op.drop_constraint("credentials_email_key", "credentials", schema="auth", type_="unique")


def downgrade() -> None:
    op.create_unique_constraint(
        "credentials_email_key", "credentials", ["email"], schema="auth"
    )
