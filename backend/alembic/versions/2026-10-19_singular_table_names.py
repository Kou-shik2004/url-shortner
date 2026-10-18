# backend/alembic/versions/2026-10-19_singular_table_names.py
# Migration: renames `links` -> `link` and `accounts` -> `account`, with their constraints and
# id sequence, to follow the singular table naming of fastapi.md.
"""singular table names

Revision ID: 0005
Revises: 0004
Create Date: 2026-10-19
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Postgres does not rename a table's constraints or sequences with the table, so each one is
# renamed to the name the naming convention in app/models/base.py gives it.


def upgrade() -> None:
    op.rename_table("links", "link")
    op.execute("ALTER TABLE link RENAME CONSTRAINT links_pkey TO link_pkey")
    op.rename_table("accounts", "account")
    op.execute("ALTER TABLE account RENAME CONSTRAINT accounts_pkey TO account_pkey")
    op.execute("ALTER TABLE account RENAME CONSTRAINT accounts_email_key TO account_email_key")
    # The column default refers to the sequence by OID, so it follows the rename.
    op.execute("ALTER SEQUENCE accounts_id_seq RENAME TO account_id_seq")


def downgrade() -> None:
    op.execute("ALTER SEQUENCE account_id_seq RENAME TO accounts_id_seq")
    op.execute("ALTER TABLE account RENAME CONSTRAINT account_email_key TO accounts_email_key")
    op.execute("ALTER TABLE account RENAME CONSTRAINT account_pkey TO accounts_pkey")
    op.rename_table("account", "accounts")
    op.execute("ALTER TABLE link RENAME CONSTRAINT link_pkey TO links_pkey")
    op.rename_table("link", "links")
