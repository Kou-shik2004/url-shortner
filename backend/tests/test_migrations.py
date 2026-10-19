# backend/tests/test_migrations.py
# Migrations 0005 (singular table names) and 0006 (link owner and Click Count) work in both
# directions on the test database.
# Sync tests: Alembic's async env.py calls asyncio.run, which cannot run inside a running loop.
import asyncio
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import pool, text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import settings

ALEMBIC_INI = str(Path(__file__).parent.parent / "alembic.ini")

# Every table, constraint and sequence 0005 renames, as Postgres reports them.
SCHEMA_QUERY = """
SELECT 'table:' || tablename FROM pg_tables WHERE schemaname = 'public'
    AND tablename <> 'alembic_version'
UNION ALL
SELECT 'constraint:' || conname FROM pg_constraint
    WHERE connamespace = 'public'::regnamespace AND conname NOT LIKE 'alembic%'
UNION ALL
SELECT 'sequence:' || sequencename FROM pg_sequences WHERE schemaname = 'public'
ORDER BY 1
"""


def query(sql: str) -> list[str]:
    """The first column of every row the query returns, read with a fresh engine."""

    async def read() -> list[str]:
        engine = create_async_engine(settings.async_database_url, poolclass=pool.NullPool)
        async with engine.connect() as conn:
            rows = list((await conn.scalars(text(sql))).all())
        await engine.dispose()
        return rows

    return asyncio.run(read())


def schema() -> list[str]:
    return query(SCHEMA_QUERY)


def test_0005_renames_to_singular_and_back() -> None:
    config = Config(ALEMBIC_INI)
    try:
        command.downgrade(config, "0004")
        assert schema() == [
            "constraint:accounts_email_key",
            "constraint:accounts_pkey",
            "constraint:links_pkey",
            "sequence:accounts_id_seq",
            "sequence:short_code_counter",
            "table:accounts",
            "table:links",
        ]
    finally:
        command.upgrade(config, "head")

    assert schema() == [
        "constraint:account_email_key",
        "constraint:account_pkey",
        "constraint:link_account_id_fkey",
        "constraint:link_pkey",
        "sequence:account_id_seq",
        "sequence:short_code_counter",
        "table:account",
        "table:link",
    ]


LINK_COLUMNS_QUERY = """
SELECT column_name || ' ' || data_type || ' ' || is_nullable || ' ' || coalesce(column_default, '-')
FROM information_schema.columns WHERE table_name = 'link' ORDER BY column_name
"""
LINK_INDEXES_QUERY = "SELECT indexdef FROM pg_indexes WHERE tablename = 'link' ORDER BY indexname"
FK_RULE_QUERY = """
SELECT confdeltype::text FROM pg_constraint WHERE conname = 'link_account_id_fkey'
"""


def test_0006_adds_link_owner_and_click_count_and_removes_them() -> None:
    config = Config(ALEMBIC_INI)
    try:
        command.downgrade(config, "0005")
        assert query(LINK_COLUMNS_QUERY) == [
            "created_at timestamp with time zone NO now()",
            "destination_url text NO -",
            "expires_at timestamp with time zone YES -",
            "short_code character varying NO -",
        ]
        assert query(LINK_INDEXES_QUERY) == [
            "CREATE UNIQUE INDEX link_pkey ON public.link USING btree (short_code)"
        ]
    finally:
        command.upgrade(config, "head")

    assert query(LINK_COLUMNS_QUERY) == [
        "account_id bigint YES -",
        "click_count bigint NO '0'::bigint",
        "created_at timestamp with time zone NO now()",
        "destination_url text NO -",
        "expires_at timestamp with time zone YES -",
        "short_code character varying NO -",
    ]
    assert query(LINK_INDEXES_QUERY) == [
        "CREATE INDEX link_account_id_idx ON public.link USING btree (account_id, created_at)",
        "CREATE UNIQUE INDEX link_pkey ON public.link USING btree (short_code)",
    ]
    # Postgres stores the ON DELETE rule as one letter; "r" is RESTRICT.
    assert query(FK_RULE_QUERY) == ["r"]
