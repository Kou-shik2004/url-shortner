# backend/tests/test_migrations.py
# Migration 0005 (singular table names) works in both directions on the test database.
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


def schema() -> list[str]:
    async def read() -> list[str]:
        engine = create_async_engine(settings.async_database_url, poolclass=pool.NullPool)
        async with engine.connect() as conn:
            names = list((await conn.scalars(text(SCHEMA_QUERY))).all())
        await engine.dispose()
        return names

    return asyncio.run(read())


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
        "constraint:link_pkey",
        "sequence:account_id_seq",
        "sequence:short_code_counter",
        "table:account",
        "table:link",
    ]
