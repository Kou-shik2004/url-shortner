# backend/tests/test_clicks.py
# Tests for ticket 07: every 302 redirect counts a Click in the general Redis, the
# flush_click_counts task moves the counts into Postgres, and list/stats show flushed + pending.
# Expected values are literals from the ticket and the spec, never read from the app.
import asyncio
import logging
import os
from collections.abc import AsyncIterator
from datetime import datetime, timedelta
from typing import Any
from urllib.parse import urlparse

import pytest
import redis
import time_machine
from httpx import AsyncClient
from redis.asyncio import Redis as AsyncRedis
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

from app.core.celery_app import celery_app
from app.core.database import engine, sync_engine
from app.core.redis import (
    get_cache_redis,
    get_redis,
    make_redis,
    redis_client,
    sync_redis_client,
)
from app.main import app
from app.services import clicks as clicks_service
from app.tasks.clicks import flush_click_counts

URLS = "/api/v1/urls"
CLICKS_LOGGER = "app.services.clicks"
PASSWORD = "correct-horse"


async def signup(client: AsyncClient, email: str) -> dict[str, str]:
    """Create an Account; return the Authorization header that signs in as it."""
    response = await client.post("/api/v1/auth/signup", json={"email": email, "password": PASSWORD})
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


async def shorten(client: AsyncClient, url: str, headers: dict[str, str] | None = None) -> str:
    """Create a Short Link (anonymous without headers); return its Short Code."""
    response = await client.post(URLS, json={"url": url}, headers=headers)
    assert response.status_code == 201
    return str(response.json()["short_code"])


async def open_link(client: AsyncClient, code: str, times: int) -> None:
    for _ in range(times):
        response = await client.get(f"{URLS}/{code}")
        assert response.status_code == 302


async def stats_count(client: AsyncClient, code: str, headers: dict[str, str]) -> int:
    response = await client.get(f"{URLS}/{code}/stats", headers=headers)
    assert response.status_code == 200
    return int(response.json()["click_count"])


async def test_five_redirects_show_click_count_five_before_any_flush(client: AsyncClient) -> None:
    account = await signup(client, "a@example.com")
    code = await shorten(client, "https://example.com/a", account)

    await open_link(client, code, 5)

    assert await stats_count(client, code, account) == 5


async def list_counts(client: AsyncClient, headers: dict[str, str]) -> dict[str, int]:
    response = await client.get(URLS, headers=headers)
    assert response.status_code == 200
    return {item["short_code"]: item["click_count"] for item in response.json()}


async def test_list_shows_each_short_links_own_pending_clicks(client: AsyncClient) -> None:
    account = await signup(client, "a@example.com")
    link_a = await shorten(client, "https://example.com/a", account)
    link_b = await shorten(client, "https://example.com/b", account)

    await open_link(client, link_a, 3)
    await open_link(client, link_b, 1)

    assert await list_counts(client, account) == {link_a: 3, link_b: 1}


async def flushed_count(code: str) -> int:
    """The flushed total stored in Postgres (the ticket's `psql` check)."""
    async with engine.connect() as conn:
        statement = text("SELECT click_count FROM link WHERE short_code = :code")
        # scalar_one: a missing row fails the test instead of reading as 0.
        return int((await conn.execute(statement, {"code": code})).scalar_one())


async def test_click_count_is_the_same_before_and_after_each_flush(client: AsyncClient) -> None:
    account = await signup(client, "a@example.com")
    code = await shorten(client, "https://example.com/a", account)

    await open_link(client, code, 5)
    before_first_flush = await stats_count(client, code, account)
    flush_click_counts()
    after_first_flush = await stats_count(client, code, account)
    await open_link(client, code, 3)
    before_second_flush = await stats_count(client, code, account)
    flush_click_counts()

    assert (before_first_flush, after_first_flush, before_second_flush) == (5, 5, 8)
    assert await stats_count(client, code, account) == 8
    assert await list_counts(client, account) == {code: 8}
    assert await flushed_count(code) == 8


def test_beat_flushes_click_counts_every_60_seconds() -> None:
    schedules = {
        entry["task"]: entry["schedule"] for entry in celery_app.conf.beat_schedule.values()
    }

    assert schedules["app.tasks.clicks.flush_click_counts"] == timedelta(seconds=60)
    assert "app.tasks.clicks.flush_click_counts" in celery_app.tasks


async def test_flush_keeps_each_short_links_clicks_apart(client: AsyncClient) -> None:
    account = await signup(client, "a@example.com")
    link_a = await shorten(client, "https://example.com/a", account)
    link_b = await shorten(client, "https://example.com/b", account)
    await open_link(client, link_a, 3)
    await open_link(client, link_b, 1)

    flush_click_counts()

    assert (await flushed_count(link_a), await flushed_count(link_b)) == (3, 1)
    assert await list_counts(client, account) == {link_a: 3, link_b: 1}


async def test_anonymous_short_link_clicks_are_counted_too(client: AsyncClient) -> None:
    code = await shorten(client, "https://example.com/a")
    await open_link(client, code, 2)

    flush_click_counts()

    assert await flushed_count(code) == 2


# ---- only a 302 counts -------------------------------------------------------------------------


async def pending_counter_keys() -> list[str]:
    return sorted(await redis_client.keys("clicks:*"))


@pytest.mark.parametrize(
    ("path", "status"),
    [("zzzzzzz", 404), ("abc", 422), ("abcdef!", 422)],
)
async def test_unknown_or_malformed_short_code_counts_no_click(
    client: AsyncClient, path: str, status: int
) -> None:
    response = await client.get(f"{URLS}/{path}")

    assert response.status_code == status
    assert await pending_counter_keys() == []


async def test_expired_short_link_counts_no_click(client: AsyncClient) -> None:
    created = (await client.post(URLS, json={"url": "https://example.com/a"})).json()
    code = created["short_code"]
    expiry = datetime.fromisoformat(created["created_at"]) + timedelta(days=10)

    with time_machine.travel(expiry, tick=False):
        response = await client.get(f"{URLS}/{code}")
    flush_click_counts()

    assert response.status_code == 410
    assert await pending_counter_keys() == []
    assert await flushed_count(code) == 0


async def test_redirect_never_writes_to_postgres(
    client: AsyncClient, postgres_queries: list[str]
) -> None:
    code = await shorten(client, "https://example.com/a")
    postgres_queries.clear()

    await open_link(client, code, 2)  # the first one misses the cache, the second hits it

    # One lookup on the cache miss (it also proves the recorder works), nothing on the cache hit.
    assert [q.split()[0] for q in postgres_queries] == ["SELECT"]


# ---- flush edge cases --------------------------------------------------------------------------


async def test_flush_with_nothing_pending_changes_nothing(client: AsyncClient) -> None:
    account = await signup(client, "a@example.com")
    code = await shorten(client, "https://example.com/a", account)
    await open_link(client, code, 4)
    flush_click_counts()

    flush_click_counts()

    assert await flushed_count(code) == 4
    assert await stats_count(client, code, account) == 4


async def test_flush_drops_clicks_of_a_short_link_that_no_longer_exists(
    client: AsyncClient,
) -> None:
    code = await shorten(client, "https://example.com/a")
    await open_link(client, code, 2)
    await redis_client.incrby("clicks:gone123", 7)  # a Short Link deleted after its Clicks

    flush_click_counts()

    assert await flushed_count(code) == 2
    assert await pending_counter_keys() == []


class ClickDuringFlushRedis(redis.Redis):
    """The real test general Redis, except a Visitor's Click lands on a counter right after the
    flush reads it: the moment between "take" and "write to Postgres". GET is covered too, so a
    flush that reads with GET and resets with DEL (not atomic) loses that Click and fails."""

    def execute_command(self, *args: Any, **options: Any) -> Any:
        # redis-py leaves execute_command untyped.
        result = super().execute_command(*args, **options)  # type: ignore[no-untyped-call]
        if args[0] in ("GET", "GETDEL") and str(args[1]).startswith("clicks:"):
            super().execute_command("INCR", args[1])  # type: ignore[no-untyped-call]
        return result


async def test_click_arriving_during_a_flush_is_kept_for_the_next_flush(
    client: AsyncClient,
) -> None:
    account = await signup(client, "a@example.com")
    code = await shorten(client, "https://example.com/a", account)
    await open_link(client, code, 5)
    clicking_redis = ClickDuringFlushRedis.from_url(
        os.environ["TEST_REDIS_URL"], decode_responses=True
    )

    clicks_service.flush_pending(clicking_redis, sync_engine)
    flushed_first = await flushed_count(code)
    shown_between = await stats_count(client, code, account)
    flush_click_counts()

    assert (flushed_first, shown_between) == (5, 6)
    assert await flushed_count(code) == 6
    assert await stats_count(client, code, account) == 6


class OtherFlushTakesFirstRedis(redis.Redis):
    """The real test general Redis, except an overlapping flush takes each counter after this
    flush found it with SCAN and before this flush's GETDEL."""

    def execute_command(self, *args: Any, **options: Any) -> Any:
        if args[0] == "GETDEL":
            super().execute_command("DEL", args[1])  # type: ignore[no-untyped-call]
        return super().execute_command(*args, **options)  # type: ignore[no-untyped-call]


async def test_flush_skips_a_counter_an_overlapping_flush_already_took(
    client: AsyncClient,
) -> None:
    code = await shorten(client, "https://example.com/a")
    await open_link(client, code, 3)
    racing_redis = OtherFlushTakesFirstRedis.from_url(
        os.environ["TEST_REDIS_URL"], decode_responses=True
    )

    clicks_service.flush_pending(racing_redis, sync_engine)

    # The other flush owns those 3 Clicks; this one must not fail or write anything.
    assert await flushed_count(code) == 0


# ---- failures ----------------------------------------------------------------------------------


async def test_clicks_survive_a_flush_while_postgres_is_down(client: AsyncClient) -> None:
    account = await signup(client, "a@example.com")
    code = await shorten(client, "https://example.com/a", account)
    await open_link(client, code, 5)
    # Same database, but a port where nothing listens: the connection is refused.
    dead_postgres = create_engine(sync_engine.url.set(port=1))

    with pytest.raises(OperationalError):
        clicks_service.flush_pending(sync_redis_client, dead_postgres)
    shown_while_down = await stats_count(client, code, account)
    flush_click_counts()  # Postgres is back: the next scheduled flush

    assert shown_while_down == 5
    assert await flushed_count(code) == 5


def use_general_redis(replacement: AsyncRedis) -> None:
    async def get_replacement() -> AsyncRedis:
        return replacement

    app.dependency_overrides[get_redis] = get_replacement


def use_cache_redis(replacement: AsyncRedis) -> None:
    async def get_replacement() -> AsyncRedis:
        return replacement

    app.dependency_overrides[get_cache_redis] = get_replacement


def dead_general_redis() -> AsyncRedis:
    """The test general Redis address, but on a port where nothing listens."""
    url = urlparse(os.environ["TEST_REDIS_URL"])
    return make_redis(url._replace(netloc=f"{url.hostname}:1").geturl())


async def test_redirect_still_works_when_the_general_redis_is_down(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    code = await shorten(client, "https://example.com/a")
    use_general_redis(dead_general_redis())

    with caplog.at_level(logging.WARNING, logger=CLICKS_LOGGER):
        response = await client.get(f"{URLS}/{code}")

    assert response.status_code == 302
    assert response.headers["location"] == "https://example.com/a"
    assert f"Click may be lost: {code}" in caplog.text


@pytest.mark.parametrize("route", ["list", "stats"])
async def test_click_counts_are_unavailable_when_the_general_redis_is_down(
    client: AsyncClient, route: str
) -> None:
    account = await signup(client, "a@example.com")
    code = await shorten(client, "https://example.com/a", account)
    use_general_redis(dead_general_redis())

    path = {"list": URLS, "stats": f"{URLS}/{code}/stats"}[route]
    response = await client.get(path, headers=account)

    assert response.status_code == 503
    assert response.json() == {"detail": "Click Counts are unavailable right now"}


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


@pytest.mark.parametrize("hung", ["general", "cache"])
async def test_redirect_does_not_wait_forever_on_a_hung_redis(
    client: AsyncClient, hung_redis: AsyncRedis, hung: str
) -> None:
    code = await shorten(client, "https://example.com/a")
    if hung == "general":
        use_general_redis(hung_redis)
    else:
        use_cache_redis(hung_redis)

    # 2 s: far above a working redirect, so only a Redis call that never gives up fails this.
    response = await asyncio.wait_for(client.get(f"{URLS}/{code}"), timeout=2)

    assert response.status_code == 302
    assert response.headers["location"] == "https://example.com/a"
