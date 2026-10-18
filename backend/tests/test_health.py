# backend/tests/test_health.py
# Tests for GET /api/v1/health: 200 when Postgres and Redis answer, 503 naming what is down.
import pytest
from httpx import AsyncClient
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import create_async_engine

from app.routers import health

# Nothing listens on port 1, so connecting to it fails like a stopped service would.
DEAD_POSTGRES_URL = "postgresql+asyncpg://shortener:shortener@localhost:1/url_shortener"
DEAD_REDIS_URL = "redis://localhost:1"


async def test_health_reports_postgres_and_redis_ok(client: AsyncClient) -> None:
    response = await client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"postgres": "ok", "redis": "ok"}


async def test_health_reports_redis_down(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    dead = Redis.from_url(DEAD_REDIS_URL)
    monkeypatch.setattr(health, "redis", dead)

    response = await client.get("/api/v1/health")
    await dead.aclose()

    assert response.status_code == 503
    assert response.json() == {"postgres": "ok", "redis": "down"}


async def test_health_reports_postgres_down(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    dead = create_async_engine(DEAD_POSTGRES_URL)
    monkeypatch.setattr(health, "engine", dead)

    response = await client.get("/api/v1/health")
    await dead.dispose()

    assert response.status_code == 503
    assert response.json() == {"postgres": "down", "redis": "ok"}


async def test_health_reports_both_down(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    dead_redis = Redis.from_url(DEAD_REDIS_URL)
    dead_postgres = create_async_engine(DEAD_POSTGRES_URL)
    monkeypatch.setattr(health, "redis", dead_redis)
    monkeypatch.setattr(health, "engine", dead_postgres)

    response = await client.get("/api/v1/health")
    await dead_redis.aclose()
    await dead_postgres.dispose()

    assert response.status_code == 503
    assert response.json() == {"postgres": "down", "redis": "down"}
