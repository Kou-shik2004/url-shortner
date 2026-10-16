# backend/tests/test_redirect_cache.py
# HTTP tests for the redirect cache (ticket 04): cache-aside in the cache Redis, "not found"
# marker, TTL from the Expiry, fallback to Postgres when the cache Redis is down, and lookup logs.
import logging
from datetime import datetime

import pytest
import time_machine
from httpx import AsyncClient
from redis.asyncio import Redis

from app.core.redis import cache_redis
from app.services import cache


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


async def test_unknown_short_code_is_looked_up_once(
    client: AsyncClient, postgres_queries: list[str]
) -> None:
    first = await client.get("/api/v1/urls/zzzzzzz")
    second = await client.get("/api/v1/urls/zzzzzzz")

    assert first.status_code == second.status_code == 404
    assert len(postgres_queries) == 1
    ttl = await cache_redis.ttl("link:zzzzzzz")
    assert 0 < ttl <= 60


async def test_cache_entry_expires_at_the_links_expiry(client: AsyncClient) -> None:
    link = await _create(client)

    await client.get(f"/api/v1/urls/{link['short_code']}")

    expires_at = datetime.fromisoformat(link["expires_at"])
    assert await cache_redis.expiretime(f"link:{link['short_code']}") == int(expires_at.timestamp())


async def test_cached_link_is_gone_at_expiry(
    client: AsyncClient, postgres_queries: list[str]
) -> None:
    link = await _create(client)
    await client.get(f"/api/v1/urls/{link['short_code']}")  # warms the cache
    postgres_queries.clear()

    with time_machine.travel(datetime.fromisoformat(link["expires_at"]), tick=False):
        response = await client.get(f"/api/v1/urls/{link['short_code']}")

    assert response.status_code == 410
    assert postgres_queries == []


async def test_redirect_falls_back_to_postgres_when_cache_redis_is_down(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    link = await _create(client)
    dead = Redis.from_url("redis://localhost:1", decode_responses=True)
    monkeypatch.setattr(cache, "cache_redis", dead)

    response = await client.get(f"/api/v1/urls/{link['short_code']}")
    await dead.aclose()

    assert response.status_code == 302
    assert response.headers["location"] == "https://example.com/page"


async def test_lookups_are_logged(client: AsyncClient, caplog: pytest.LogCaptureFixture) -> None:
    link = await _create(client)
    code = link["short_code"]

    with caplog.at_level(logging.INFO, logger="app.services.cache"):
        await client.get(f"/api/v1/urls/{code}")
        await client.get(f"/api/v1/urls/{code}")

    assert [record.getMessage() for record in caplog.records] == [
        f"cache miss: {code} -> Postgres lookup",
        f"cache hit: {code}",
    ]
