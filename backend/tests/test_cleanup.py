# Tests for ticket 09: delete_expired_links removes every expired Short Link from Postgres, the
# cache Redis and the general Redis, and leaves unexpired and Account Short Links alone.
# Expected values are literals from the spec and the ticket, never read from the app.
import os
from datetime import datetime, timedelta
from typing import cast
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

import pytest
import redis
import time_machine
from celery.schedules import crontab
from httpx import AsyncClient
from redis.exceptions import RedisError
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from app.core.celery_app import celery_app
from app.core.database import engine, sync_engine
from app.core.redis import (
    cache_redis_client,
    redis_client,
    sync_cache_redis_client,
    sync_redis_client,
)
from app.services import links as links_service
from app.tasks.links import delete_expired_links

URLS = "/api/v1/urls"
PASSWORD = "correct-horse"
TEN_DAYS = timedelta(days=10)


async def signup(client: AsyncClient, email: str) -> dict[str, str]:
    """Create an Account; return the Authorization header that signs in as it."""
    response = await client.post("/api/v1/auth/signup", json={"email": email, "password": PASSWORD})
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


async def shorten(
    client: AsyncClient, url: str, headers: dict[str, str] | None = None
) -> tuple[str, datetime]:
    """Create a Short Link (anonymous without headers); return its Short Code and creation time."""
    response = await client.post(URLS, json={"url": url}, headers=headers)
    assert response.status_code == 201
    body = response.json()
    return str(body["short_code"]), datetime.fromisoformat(body["created_at"])


async def open_link(client: AsyncClient, code: str) -> None:
    response = await client.get(f"{URLS}/{code}")
    assert response.status_code == 302


async def set_expiry(code: str, expires_at: str) -> None:
    async with engine.begin() as conn:
        query = text("UPDATE link SET expires_at = :expires_at WHERE short_code = :code")
        await conn.execute(query, {"code": code, "expires_at": datetime.fromisoformat(expires_at)})


async def row_exists(code: str) -> bool:
    async with engine.connect() as conn:
        query = text("SELECT 1 FROM link WHERE short_code = :code")
        return await conn.scalar(query, {"code": code}) is not None


async def cache_entry(code: str) -> str | None:
    """The redirect cache entry in the cache Redis."""
    # cast: redis-py types sync and async results together; this async client returns str | None.
    return cast("str | None", await cache_redis_client.get(f"link:{code}"))


async def pending_counter(code: str) -> str | None:
    """The pending Click counter in the general Redis."""
    return cast("str | None", await redis_client.get(f"clicks:{code}"))


async def test_cleanup_deletes_the_expired_link_and_leaves_the_others(
    client: AsyncClient,
) -> None:
    account = await signup(client, "a@example.com")
    expired, created_at = await shorten(client, "https://example.com/expired")
    owned, _ = await shorten(client, "https://example.com/owned", account)
    fresh, _ = await shorten(client, "https://example.com/fresh")
    # Postgres now() ignores time-machine, so the fresh link gets an Expiry past the travel below.
    await set_expiry(fresh, "2099-01-01T00:00:00+00:00")
    for code in (expired, owned, fresh):
        await open_link(client, code)  # warms the cache and leaves 1 pending Click

    with time_machine.travel(created_at + timedelta(days=11), tick=False):
        before = await client.get(f"{URLS}/{expired}")
        deleted = delete_expired_links()
        after = await client.get(f"{URLS}/{expired}")
        owned_redirect = await client.get(f"{URLS}/{owned}")
        fresh_redirect = await client.get(f"{URLS}/{fresh}")

    assert before.status_code == 410
    assert deleted == 1
    assert after.status_code == 404
    assert await row_exists(expired) is False
    assert await pending_counter(expired) is None
    assert await row_exists(owned) is True
    assert (
        await cache_entry(owned)
        == '{"destination_url":"https://example.com/owned","expires_at":null}'
    )
    assert await pending_counter(owned) == "2"
    assert owned_redirect.status_code == 302
    assert owned_redirect.headers["location"] == "https://example.com/owned"
    assert await row_exists(fresh) is True
    assert (
        await cache_entry(fresh)
        == '{"destination_url":"https://example.com/fresh","expires_at":"2099-01-01T00:00:00Z"}'
    )
    assert await pending_counter(fresh) == "2"
    assert fresh_redirect.status_code == 302
    assert fresh_redirect.headers["location"] == "https://example.com/fresh"


@pytest.mark.parametrize(
    ("moment", "deleted", "kept"),
    [(-timedelta(seconds=1), 0, True), (timedelta(0), 1, False)],
    ids=["one_second_before_expiry", "at_expiry"],
)
async def test_cleanup_deletes_a_link_from_the_exact_moment_of_its_expiry(
    client: AsyncClient, moment: timedelta, deleted: int, kept: bool
) -> None:
    code, created_at = await shorten(client, "https://example.com/a")

    with time_machine.travel(created_at + TEN_DAYS + moment, tick=False):
        count = delete_expired_links()

    assert count == deleted
    assert await row_exists(code) is kept


async def test_cleanup_deletes_every_expired_link(client: AsyncClient) -> None:
    first, _ = await shorten(client, "https://example.com/first")
    second, _ = await shorten(client, "https://example.com/second")
    await set_expiry(first, "2020-01-01T00:00:00+00:00")
    await set_expiry(second, "2020-01-02T00:00:00+00:00")
    await redis_client.set(f"clicks:{first}", "3")
    await redis_client.set(f"clicks:{second}", "4")
    await cache_redis_client.set(f"link:{first}", "x")
    await cache_redis_client.set(f"link:{second}", "y")

    count = delete_expired_links()

    assert count == 2
    for code in (first, second):
        assert await row_exists(code) is False
        assert await cache_entry(code) is None
        assert await pending_counter(code) is None
        assert (await client.get(f"{URLS}/{code}")).status_code == 404


def test_cleanup_on_an_empty_table_deletes_nothing() -> None:
    assert delete_expired_links() == 0


async def test_running_the_cleanup_again_is_safe(client: AsyncClient) -> None:
    account = await signup(client, "a@example.com")
    owned, _ = await shorten(client, "https://example.com/owned", account)
    code, _ = await shorten(client, "https://example.com/a")
    await set_expiry(code, "2020-01-01T00:00:00+00:00")

    first_run = delete_expired_links()
    second_run = delete_expired_links()

    assert (first_run, second_run) == (1, 0)
    assert await row_exists(owned) is True


def dead_redis(env_var: str) -> redis.Redis:
    """The test Redis address from `env_var`, but on a port where nothing listens."""
    url = urlparse(os.environ[env_var])
    return redis.Redis.from_url(url._replace(netloc=f"{url.hostname}:1").geturl())


async def test_postgres_down_fails_the_cleanup_before_touching_redis(
    client: AsyncClient,
) -> None:
    code, _ = await shorten(client, "https://example.com/a")
    await set_expiry(code, "2020-01-01T00:00:00+00:00")
    await redis_client.set(f"clicks:{code}", "2")
    await cache_redis_client.set(f"link:{code}", "cached")
    # Same database, but a port where nothing listens: the connection is refused.
    dead_postgres = create_engine(sync_engine.url.set(port=1))

    with pytest.raises(SQLAlchemyError):
        links_service.delete_expired_links(
            dead_postgres, sync_redis_client, sync_cache_redis_client
        )

    assert await row_exists(code) is True
    assert await cache_entry(code) == "cached"
    assert await pending_counter(code) == "2"


async def test_cache_redis_down_fails_the_cleanup_after_the_rows_are_gone(
    client: AsyncClient,
) -> None:
    """Decided in ticket 09: no retry; the next run has nothing left to do and must not fail."""
    code, _ = await shorten(client, "https://example.com/a")
    await set_expiry(code, "2020-01-01T00:00:00+00:00")

    with pytest.raises(RedisError):
        links_service.delete_expired_links(
            sync_engine, sync_redis_client, dead_redis("TEST_CACHE_REDIS_URL")
        )

    assert await row_exists(code) is False
    assert delete_expired_links() == 0


async def test_general_redis_down_fails_the_cleanup_after_the_rows_are_gone(
    client: AsyncClient,
) -> None:
    """The counter is the last step: the cache entry is already gone, and the next flush takes
    the leftover counter."""
    code, _ = await shorten(client, "https://example.com/a")
    await set_expiry(code, "2020-01-01T00:00:00+00:00")
    await redis_client.set(f"clicks:{code}", "2")
    await cache_redis_client.set(f"link:{code}", "cached")

    with pytest.raises(RedisError):
        links_service.delete_expired_links(
            sync_engine, dead_redis("TEST_REDIS_URL"), sync_cache_redis_client
        )

    assert await row_exists(code) is False
    assert await cache_entry(code) is None
    assert await pending_counter(code) == "2"  # the failure is real: the counter is still there
    assert delete_expired_links() == 0


def test_beat_runs_the_cleanup_daily_at_midnight_utc() -> None:
    schedules = {
        entry["task"]: entry["schedule"] for entry in celery_app.conf.beat_schedule.values()
    }

    assert schedules["app.tasks.links.delete_expired_links"] == crontab(minute=0, hour=0)
    assert "app.tasks.links.delete_expired_links" in celery_app.tasks
    assert celery_app.timezone == ZoneInfo("UTC")
