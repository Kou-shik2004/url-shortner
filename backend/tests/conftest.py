# backend/tests/conftest.py
# Shared pytest setup: test database and Redis, migrations, clean state per test, HTTP client,
# and the dead and hung Redis clients that simulate an outage.
import os

# Point the app at the test database and the test Redis dbs before any app module reads settings.
os.environ["DATABASE_URL"] = os.environ["TEST_DATABASE_URL"]
os.environ["REDIS_URL"] = os.environ["TEST_REDIS_URL"]
os.environ["LINKS_CACHE_REDIS_URL"] = os.environ["TEST_CACHE_REDIS_URL"]
# A fixed value, so tests can state the expected Short Link URL as a literal.
os.environ["LINKS_PUBLIC_BASE_URL"] = "http://localhost:8000/api/v1/urls"
# 32 bytes is the minimum HS256 key length; a shorter dev secret makes PyJWT warn on every call.
os.environ["AUTH_JWT_SECRET"] = "test-secret-test-secret-test-secret"
os.environ["ENVIRONMENT"] = "local"

import asyncio
from collections.abc import AsyncIterator, Callable, Iterator
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlparse

import pytest
from alembic import command
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from limits.aio.strategies import SlidingWindowCounterRateLimiter
from redis.asyncio import Redis as AsyncRedis
from sqlalchemy import event, text

from app.constants.ratelimit import KEY_PREFIX
from app.core.config import ratelimit_settings
from app.core.database import engine
from app.core.ratelimit import make_rate_limiter
from app.core.redis import (
    cache_redis_client,
    get_cache_redis,
    get_redis,
    make_redis,
    redis_client,
)
from app.dependencies.ratelimit import get_rate_limiter
from app.main import app
from app.models.base import Base

ALEMBIC_INI = str(Path(__file__).parent.parent / "alembic.ini")


@pytest.fixture(scope="session", autouse=True)
def migrated_database() -> Iterator[None]:
    command.upgrade(Config(ALEMBIC_INI), "head")
    yield


@pytest.fixture(autouse=True)
async def clean_state() -> None:
    tables = ", ".join(table.name for table in Base.metadata.sorted_tables)
    if tables:  # TRUNCATE with an empty table list is a syntax error
        async with engine.begin() as conn:
            await conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    await redis_client.flushdb()
    await cache_redis_client.flushdb()


@pytest.fixture(autouse=True)
def clear_dependency_overrides() -> Iterator[None]:
    """A test that swaps a dependency (a dead Redis, a dead Postgres) never leaks it to the next."""
    yield
    app.dependency_overrides.clear()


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


# ---- a failing Redis (fastapi.md, Testing: swap the injected client) ------------------------


def use_general_redis(replacement: AsyncRedis) -> None:
    async def get_replacement() -> AsyncRedis:
        return replacement

    app.dependency_overrides[get_redis] = get_replacement


def use_rate_limiter_on(redis: AsyncRedis) -> None:
    """Count rate limits in `redis` (a dead or hung one) instead of the general Redis."""
    limiter = make_rate_limiter(redis)

    async def get_replacement() -> SlidingWindowCounterRateLimiter:
        return limiter

    app.dependency_overrides[get_rate_limiter] = get_replacement


def use_cache_redis(replacement: AsyncRedis) -> None:
    async def get_replacement() -> AsyncRedis:
        return replacement

    app.dependency_overrides[get_cache_redis] = get_replacement


def dead_general_redis() -> AsyncRedis:
    """The test general Redis address, but on a port where nothing listens."""
    url = urlparse(os.environ["TEST_REDIS_URL"])
    return make_redis(url._replace(netloc=f"{url.hostname}:1").geturl())


@pytest.fixture
async def hung_redis() -> AsyncIterator[AsyncRedis]:
    """A client built like the app's, talking to a server that accepts connections and never
    answers: a hung Redis, not a dead one."""

    async def never_answer(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        await reader.read()  # waits until the client goes away

    server = await asyncio.start_server(never_answer, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    client = make_redis(f"redis://127.0.0.1:{port}/0")
    yield client
    await client.aclose()
    server.close()
    server.close_clients()
    await server.wait_closed()


# ---- rate limiting (ticket 10) --------------------------------------------------------------


@asynccontextmanager
async def client_from(ip: str, **headers: str) -> AsyncIterator[AsyncClient]:
    """A client whose requests arrive from `ip`, the way a Visitor's IP reaches the app."""
    transport = ASGITransport(app=app, client=(ip, 5000))
    async with AsyncClient(transport=transport, base_url="https://test", headers=headers) as c:
        yield c


async def age_rate_limits(seconds: float) -> None:
    """Make every rate limit counter `seconds` older. The counters live in Redis and expire by
    Redis's own clock, which time-machine cannot move, so their expiry is brought closer instead."""
    async for key in redis_client.scan_iter(match=f"{KEY_PREFIX}*"):
        remaining = await redis_client.pttl(key)
        if remaining <= seconds * 1000:
            await redis_client.delete(key)
        else:
            await redis_client.pexpire(key, int(remaining - seconds * 1000))


SetLimits = Callable[..., None]


@pytest.fixture
def limits(monkeypatch: pytest.MonkeyPatch) -> SetLimits:
    """Change settings for one test: limits(DEFAULT=3). Names are RateLimitConfig fields."""

    def set_limits(**values: int | str | None) -> None:
        for name, value in values.items():
            monkeypatch.setattr(ratelimit_settings, name, value)

    return set_limits
