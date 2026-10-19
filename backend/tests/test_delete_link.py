# backend/tests/test_delete_link.py
# Tests for ticket 08: DELETE /api/v1/urls/{short_code} answers 202 and queues delete_link, which
# removes the Postgres row, the redirect cache key and the pending Click counter.
# Expected values are literals from the spec and the ticket, never read from the app.
import json
import os
from collections.abc import Awaitable
from typing import cast
from urllib.parse import urlparse

import pytest
import redis
from httpx import AsyncClient
from redis.exceptions import RedisError
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from app.core.database import engine, sync_engine
from app.core.redis import (
    cache_redis_client,
    redis_client,
    sync_cache_redis_client,
    sync_redis_client,
)
from app.services import links as links_service
from app.tasks.clicks import flush_click_counts
from app.tasks.links import delete_link

URLS = "/api/v1/urls"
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


async def queued_tasks() -> list[tuple[str, str]]:
    """(task name, args) of every message waiting in the Celery queue of the general Redis."""
    messages = await cast("Awaitable[list[str]]", redis_client.lrange("celery", 0, -1))
    return [
        (headers["task"], headers["argsrepr"])
        for headers in (json.loads(message)["headers"] for message in messages)
    ]


async def test_delete_own_link_is_accepted_and_queues_delete_link(client: AsyncClient) -> None:
    account = await signup(client, "a@example.com")
    code = await shorten(client, "https://example.com/a", account)

    response = await client.delete(f"{URLS}/{code}", headers=account)

    assert response.status_code == 202
    assert response.content == b""
    assert await queued_tasks() == [("app.tasks.links.delete_link", f"('{code}',)")]


async def test_after_delete_link_runs_the_short_link_is_gone_everywhere(
    client: AsyncClient,
) -> None:
    account = await signup(client, "a@example.com")
    code = await shorten(client, "https://example.com/a", account)
    await open_link(client, code, 3)  # warms the cache and leaves 3 pending Clicks
    assert (
        await cache_entry(code) == '{"destination_url":"https://example.com/a","expires_at":null}'
    )
    assert await pending_counter(code) == "3"

    response = await client.delete(f"{URLS}/{code}", headers=account)
    delete_link(code)

    assert response.status_code == 202
    # Storage first: the 404 redirect below writes a "not found" marker into the cache.
    assert await row_exists(code) is False
    assert await cache_entry(code) is None
    assert await pending_counter(code) is None
    assert (await client.get(f"{URLS}/{code}")).status_code == 404
    assert (await client.get(f"{URLS}/{code}/stats", headers=account)).status_code == 404
    assert (await client.get(URLS, headers=account)).json() == []


async def test_before_delete_link_runs_the_short_link_still_works(client: AsyncClient) -> None:
    """The accepted trade-off: the route only queues; nothing is removed until the task runs."""
    account = await signup(client, "a@example.com")
    code = await shorten(client, "https://example.com/a", account)

    response = await client.delete(f"{URLS}/{code}", headers=account)

    assert response.status_code == 202
    redirect = await client.get(f"{URLS}/{code}")
    assert redirect.status_code == 302
    assert redirect.headers["location"] == "https://example.com/a"
    stats = await client.get(f"{URLS}/{code}/stats", headers=account)
    assert stats.status_code == 200
    assert stats.json()["click_count"] == 1


async def test_deleting_one_link_leaves_the_accounts_other_link_alone(client: AsyncClient) -> None:
    account = await signup(client, "a@example.com")
    gone = await shorten(client, "https://example.com/gone", account)
    kept = await shorten(client, "https://example.com/kept", account)
    await open_link(client, gone, 1)
    await open_link(client, kept, 2)

    await client.delete(f"{URLS}/{gone}", headers=account)
    delete_link(gone)

    assert await row_exists(kept) is True
    assert (
        await cache_entry(kept)
        == '{"destination_url":"https://example.com/kept","expires_at":null}'
    )
    assert await pending_counter(kept) == "2"
    redirect = await client.get(f"{URLS}/{kept}")
    assert redirect.status_code == 302
    assert redirect.headers["location"] == "https://example.com/kept"
    listed = (await client.get(URLS, headers=account)).json()
    assert [(item["short_code"], item["click_count"]) for item in listed] == [(kept, 3)]


@pytest.mark.parametrize("owner", ["other_account", "anonymous", "unknown"])
async def test_deleting_a_link_that_is_not_yours_is_404_and_changes_nothing(
    client: AsyncClient, owner: str
) -> None:
    caller = await signup(client, "caller@example.com")
    if owner == "other_account":
        other = await signup(client, "other@example.com")
        code = await shorten(client, "https://example.com/a", other)
    elif owner == "anonymous":
        code = await shorten(client, "https://example.com/a")
    else:
        code = "Zz9Zz9Z"  # well-formed, never created

    response = await client.delete(f"{URLS}/{code}", headers=caller)

    assert response.status_code == 404
    assert response.json() == {"detail": "Short Link not found"}
    assert await queued_tasks() == []
    if owner != "unknown":
        assert await row_exists(code) is True
        assert (await client.get(f"{URLS}/{code}")).status_code == 302


@pytest.mark.parametrize(
    "headers", [None, {"Authorization": "Bearer not-a-token"}], ids=["no_token", "bad_token"]
)
async def test_deleting_without_a_valid_token_is_401(
    client: AsyncClient, headers: dict[str, str] | None
) -> None:
    account = await signup(client, "a@example.com")
    code = await shorten(client, "https://example.com/a", account)

    response = await client.delete(f"{URLS}/{code}", headers=headers)

    assert response.status_code == 401
    assert await queued_tasks() == []
    assert await row_exists(code) is True


@pytest.mark.parametrize("code", ["abc", "abcdefgh", "abc-def"])
async def test_deleting_a_malformed_short_code_is_422(client: AsyncClient, code: str) -> None:
    account = await signup(client, "a@example.com")

    response = await client.delete(f"{URLS}/{code}", headers=account)

    assert response.status_code == 422
    assert await queued_tasks() == []


async def test_deleting_the_same_link_again_after_the_task_is_404(client: AsyncClient) -> None:
    account = await signup(client, "a@example.com")
    code = await shorten(client, "https://example.com/a", account)
    await client.delete(f"{URLS}/{code}", headers=account)
    delete_link(code)

    response = await client.delete(f"{URLS}/{code}", headers=account)

    assert response.status_code == 404


async def test_running_delete_link_twice_is_safe(client: AsyncClient) -> None:
    account = await signup(client, "a@example.com")
    code = await shorten(client, "https://example.com/a", account)
    await open_link(client, code, 1)

    delete_link(code)
    delete_link(code)  # a second queued task, or a retry: must not fail

    assert await row_exists(code) is False
    assert await cache_entry(code) is None
    assert await pending_counter(code) is None


async def test_delete_link_removes_redis_copies_even_when_the_row_is_already_gone(
    client: AsyncClient,
) -> None:
    """A retry after a Redis failure finds the row already deleted and must still clean Redis."""
    account = await signup(client, "a@example.com")
    code = await shorten(client, "https://example.com/a", account)
    await open_link(client, code, 1)
    async with engine.begin() as conn:
        await conn.execute(text("DELETE FROM link WHERE short_code = :code"), {"code": code})

    delete_link(code)

    assert await cache_entry(code) is None
    assert await pending_counter(code) is None


def dead_redis(env_var: str) -> redis.Redis:
    """The test Redis address from `env_var`, but on a port where nothing listens."""
    url = urlparse(os.environ[env_var])
    return redis.Redis.from_url(url._replace(netloc=f"{url.hostname}:1").geturl())


async def test_cache_redis_down_fails_the_task_and_running_it_again_finishes_it(
    client: AsyncClient,
) -> None:
    account = await signup(client, "a@example.com")
    code = await shorten(client, "https://example.com/a", account)
    await open_link(client, code, 2)

    with pytest.raises(RedisError):
        links_service.delete_link(
            sync_engine, sync_redis_client, dead_redis("TEST_CACHE_REDIS_URL"), code
        )
    cached_while_down = await cache_entry(code)
    links_service.delete_link(sync_engine, sync_redis_client, sync_cache_redis_client, code)

    assert (
        cached_while_down == '{"destination_url":"https://example.com/a","expires_at":null}'
    )  # the failure is real: the entry is still there
    assert await row_exists(code) is False
    assert await cache_entry(code) is None
    assert await pending_counter(code) is None


async def test_general_redis_down_fails_the_task_and_running_it_again_finishes_it(
    client: AsyncClient,
) -> None:
    account = await signup(client, "a@example.com")
    code = await shorten(client, "https://example.com/a", account)
    await open_link(client, code, 2)

    with pytest.raises(RedisError):
        links_service.delete_link(
            sync_engine, dead_redis("TEST_REDIS_URL"), sync_cache_redis_client, code
        )
    pending_while_down = await pending_counter(code)
    links_service.delete_link(sync_engine, sync_redis_client, sync_cache_redis_client, code)

    assert pending_while_down == "2"
    assert await pending_counter(code) is None


async def test_postgres_down_fails_the_task_before_touching_redis(client: AsyncClient) -> None:
    account = await signup(client, "a@example.com")
    code = await shorten(client, "https://example.com/a", account)
    await open_link(client, code, 2)
    # Same database, but a port where nothing listens: the connection is refused.
    dead_postgres = create_engine(sync_engine.url.set(port=1))

    with pytest.raises(SQLAlchemyError):
        links_service.delete_link(dead_postgres, sync_redis_client, sync_cache_redis_client, code)

    assert await row_exists(code) is True
    assert (
        await cache_entry(code) == '{"destination_url":"https://example.com/a","expires_at":null}'
    )
    assert await pending_counter(code) == "2"


async def test_a_click_counted_after_the_delete_does_not_break_the_flush(
    client: AsyncClient,
) -> None:
    """A redirect already past its lookup can count a Click after delete_link ran."""
    account = await signup(client, "a@example.com")
    code = await shorten(client, "https://example.com/a", account)
    kept = await shorten(client, "https://example.com/kept", account)
    await open_link(client, kept, 4)
    delete_link(code)
    await redis_client.incr(f"clicks:{code}")

    flush_click_counts()

    assert await pending_counter(code) is None
    listed = (await client.get(URLS, headers=account)).json()
    assert [(item["short_code"], item["click_count"]) for item in listed] == [(kept, 4)]
