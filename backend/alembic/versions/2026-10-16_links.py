# backend/alembic/versions/2026-10-16_links.py
# Migration: creates the `links` table and the `short_code_counter` sequence.
"""links

Revision ID: 0002
Revises: 0001
Create Date: 2026-10-16
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(sa.schema.CreateSequence(sa.Sequence("short_code_counter")))
    op.create_table(
        "links",
        sa.Column("short_code", sa.String(7), primary_key=True),
        sa.Column("destination_url", sa.Text(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )


def downgrade() -> None:
    op.drop_table("links")
    op.execute(sa.schema.DropSequence(sa.Sequence("short_code_counter")))
