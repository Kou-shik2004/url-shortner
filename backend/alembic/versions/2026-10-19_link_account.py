# Migration: adds `account_id` (owner Account, null for anonymous) and `click_count` to `link`,
# plus the index the list of an Account's Short Links uses (ticket 06).
"""link account and click count

Revision ID: 0006
Revises: 0005
Create Date: 2026-10-19
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("link", sa.Column("account_id", sa.BigInteger(), nullable=True))
    # RESTRICT: CASCADE would leave the deleted links' cache entries and Click counters in
    # Redis, so they could keep redirecting; links must go through delete_link (ticket 08) first.
    op.create_foreign_key(
        "link_account_id_fkey", "link", "account", ["account_id"], ["id"], ondelete="RESTRICT"
    )
    op.add_column(
        "link",
        sa.Column("click_count", sa.BigInteger(), server_default="0", nullable=False),
    )
    op.create_index("link_account_id_idx", "link", ["account_id", "created_at"])


def downgrade() -> None:
    op.drop_index("link_account_id_idx", table_name="link")
    op.drop_column("link", "click_count")
    op.drop_constraint("link_account_id_fkey", "link", type_="foreignkey")
    op.drop_column("link", "account_id")
