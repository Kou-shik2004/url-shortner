# backend/tests/conftest.py
# Shared pytest setup: test database and Redis, migrations, clean state per test, HTTP client.
import os

# Point the app at the test database and the test Redis dbs before any app module reads settings.
os.environ["DATABASE_URL"] = os.environ["TEST_DATABASE_URL"]
os.environ["REDIS_URL"] = os.environ["TEST_REDIS_URL"]
os.environ["CACHE_REDIS_URL"] = os.environ["TEST_CACHE_REDIS_URL"]

from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, text

from app.core.db import engine
from app.core.redis import cache_redis, redis
from app.main import app
from app.models import Base


@pytest.fixture(scope="session", autouse=True)
def migrated_database() -> Iterator[None]:
    command.upgrade(Config(str(Path(__file__).parent.parent / "alembic.ini")), "head")
    yield


@pytest.fixture(autouse=True)
async def clean_state() -> None:
    tables = ", ".join(table.name for table in Base.metadata.sorted_tables)
    if tables:  # TRUNCATE with an empty table list is a syntax error
        async with engine.begin() as conn:
            await conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    await redis.flushdb()
    await cache_redis.flushdb()


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client


@pytest.fixture
def postgres_queries() -> Iterator[list[str]]:
    """Every SQL statement sent to Postgres while the test runs; call .clear() to start counting."""
    statements: list[str] = []

    def record(conn, cursor, statement, parameters, context, executemany) -> None:  # type: ignore[no-untyped-def]
        statements.append(statement)

    # Async engines take events on their sync_engine.
    event.listen(engine.sync_engine, "before_cursor_execute", record)
    yield statements
    event.remove(engine.sync_engine, "before_cursor_execute", record)
