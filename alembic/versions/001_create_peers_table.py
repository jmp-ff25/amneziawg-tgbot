"""create peers table

Revision ID: 001
Revises:
Create Date: 2026-05-12
"""

from alembic import op
import sqlalchemy as sa

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "peers",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("public_key", sa.String(), nullable=False, unique=True),
        sa.Column("private_key", sa.String(), nullable=False),
        sa.Column("preshared_key", sa.String(), nullable=False),
        sa.Column("ip", sa.String(), nullable=False, unique=True),
        sa.Column("vpn_link", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("user_id", sa.String(), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("peers")
