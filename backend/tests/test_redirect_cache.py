# backend/tests/test_redirect_cache.py
# HTTP tests for the redirect cache (ticket 04): cache-aside in the cache Redis, "not found"
# marker, TTL from the Expiry, fallback to Postgres when the cache Redis fails, and lookup logs.
import logging
import os
from datetime import datetime, timedelta

import pytest
import time_machine
from httpx import AsyncClient
from redis.asyncio import Redis
from redis.exceptions import RedisError
from sqlalchemy import text

from app.core.database import engine
from app.core.redis import cache_redis_client as cache_redis
from app.core.redis import get_cache_redis
from app.main import app

TEN_DAYS = timedelta(days=10)
CACHE_LOGGER = "app.services.cache"


class WriteRefusingRedis(Redis):
    """The real test cache Redis, except every write fails (as a full or read-only Redis would)."""

    async def set(self, *args: object, **kwargs: object) -> None:
        raise RedisError("write refused")


def use_cache_redis(replacement: Redis) -> None:
    async def get_replacement() -> Redis:
        return replacement

    app.dependency_overrides[get_cache_redis] = get_replacement


def write_refusing_cache_redis() -> Redis:
    refusing: Redis = WriteRefusingRedis.from_url(
        os.environ["TEST_CACHE_REDIS_URL"], decode_responses=True
    )
    return refusing


async def _create(client: AsyncClient) -> dict[str, str]:
    created = await client.post("/api/v1/urls", json={"url": "https://example.com/page"})
    return created.json()  # type: ignore[no-any-return]


async def test_second_redirect_is_served_without_postgres(
    client: AsyncClient, postgres_queries: list[str]
) -> None:
    link = await _create(client)
    postgres_queries.clear()

    first = await client.get(f"/api/v1/urls/{link['short_code']}")
    queries_after_first = len(postgres_queries)
    second = await client.get(f"/api/v1/urls/{link['short_code']}")

    assert first.status_code == second.status_code == 302
    assert second.headers["location"] == "https://example.com/page"
    assert queries_after_first == 1
    assert len(postgres_queries) == 1  # the second redirect added none


async def test_cached_redirect_goes_to_the_right_destination_url(client: AsyncClient) -> None:
    first = await client.post("/api/v1/urls", json={"url": "https://example.com/first"})
    second = await client.post("/api/v1/urls", json={"url": "https://example.com/second"})
    codes = [first.json()["short_code"], second.json()["short_code"]]
    for code in codes:  # warm the cache for both
        await client.get(f"/api/v1/urls/{code}")

    cached_first = await client.get(f"/api/v1/urls/{codes[0]}")
    cached_second = await client.get(f"/api/v1/urls/{codes[1]}")

    assert cached_first.headers["location"] == "https://example.com/first"
    assert cached_second.headers["location"] == "https://example.com/second"


async def test_unknown_short_code_is_looked_up_once(
    client: AsyncClient, postgres_queries: list[str]
) -> None:
    first = await client.get("/api/v1/urls/zzzzzzz")
    second = await client.get("/api/v1/urls/zzzzzzz")

    assert first.status_code == second.status_code == 404
    assert len(postgres_queries) == 1
    ttl = await cache_redis.ttl("link:zzzzzzz")
    assert 0 < ttl <= 60  # the "not found" marker lives at most 60 seconds (spec)


async def test_cache_entry_ends_exactly_10_days_after_creation(client: AsyncClient) -> None:
    link = await _create(client)

    await client.get(f"/api/v1/urls/{link['short_code']}")

    created_at = datetime.fromisoformat(link["created_at"])
    # redis-py types expiretime as a plain int even on the async client; it is awaitable.
    assert await cache_redis.expiretime(f"link:{link['short_code']}") == int(  # type: ignore[misc]
        (created_at + TEN_DAYS).timestamp()
    )


async def test_cached_link_is_gone_at_expiry(
    client: AsyncClient, postgres_queries: list[str]
) -> None:
    link = await _create(client)
    await client.get(f"/api/v1/urls/{link['short_code']}")  # warms the cache
    postgres_queries.clear()

    created_at = datetime.fromisoformat(link["created_at"])
    with time_machine.travel(created_at + TEN_DAYS, tick=False):
        response = await client.get(f"/api/v1/urls/{link['short_code']}")

    assert response.status_code == 410
    assert postgres_queries == []


async def test_cached_link_works_just_before_expiry(client: AsyncClient) -> None:
    link = await _create(client)
    await client.get(f"/api/v1/urls/{link['short_code']}")  # warms the cache

    created_at = datetime.fromisoformat(link["created_at"])
    with time_machine.travel(created_at + TEN_DAYS - timedelta(seconds=1), tick=False):
        response = await client.get(f"/api/v1/urls/{link['short_code']}")

    assert response.status_code == 302


async def test_expired_link_is_gone_on_a_cold_cache(client: AsyncClient) -> None:
    # time-machine only moves Python's clock, so here Postgres itself holds a past Expiry,
    # as it would 10 days later: the redirect reads it from Postgres and must still say 410.
    link = await _create(client)
    async with engine.begin() as conn:
        await conn.execute(
            text("UPDATE link SET expires_at = now() - interval '1 second' WHERE short_code = :c"),
            {"c": link["short_code"]},
        )

    response = await client.get(f"/api/v1/urls/{link['short_code']}")

    assert response.status_code == 410
    # Redis drops a key whose expiry time has already passed, so nothing stale is left behind.
    assert await cache_redis.exists(f"link:{link['short_code']}") == 0


async def test_redirect_falls_back_to_postgres_when_cache_redis_is_down(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    link = await _create(client)
    dead = Redis.from_url("redis://localhost:1", decode_responses=True)
    use_cache_redis(dead)

    with caplog.at_level(logging.WARNING, logger=CACHE_LOGGER):
        response = await client.get(f"/api/v1/urls/{link['short_code']}")
    await dead.aclose()

    assert response.status_code == 302
    assert response.headers["location"] == "https://example.com/page"
    assert any("cache Redis unavailable" in record.getMessage() for record in caplog.records)


async def test_redirect_still_works_when_the_cache_cannot_be_written(
    client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    # Reading the cache works (it is empty), only storing the result fails.
    link = await _create(client)
    refusing = write_refusing_cache_redis()
    use_cache_redis(refusing)

    with caplog.at_level(logging.WARNING, logger=CACHE_LOGGER):
        response = await client.get(f"/api/v1/urls/{link['short_code']}")
    await refusing.aclose()

    assert response.status_code == 302
    assert response.headers["location"] == "https://example.com/page"
    assert any("not cached" in record.getMessage() for record in caplog.records)


async def test_unknown_short_code_is_still_404_when_the_cache_cannot_be_written(
    client: AsyncClient,
) -> None:
    refusing = write_refusing_cache_redis()
    use_cache_redis(refusing)

    response = await client.get("/api/v1/urls/zzzzzzz")
    await refusing.aclose()

    assert response.status_code == 404


async def test_lookups_are_logged(client: AsyncClient, caplog: pytest.LogCaptureFixture) -> None:
    link = await _create(client)
    code = link["short_code"]

    with caplog.at_level(logging.INFO, logger=CACHE_LOGGER):
        await client.get(f"/api/v1/urls/{code}")
        await client.get(f"/api/v1/urls/{code}")

    assert [record.getMessage() for record in caplog.records] == [
        f"cache miss: {code} -> Postgres lookup",
        f"cache hit: {code}",
    ]
