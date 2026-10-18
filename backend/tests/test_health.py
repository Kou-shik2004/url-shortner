# backend/tests/test_health.py
# Tests for GET /api/v1/health: 200 when Postgres and Redis answer, 503 naming what is down.
# A stopped service is simulated by swapping in a client for a port nothing listens on.
from collections.abc import AsyncIterator

from httpx import AsyncClient
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.core.database import get_db
from app.core.redis import get_redis
from app.main import app

# Nothing listens on port 1, so connecting to it fails like a stopped service would.
DEAD_POSTGRES_URL = "postgresql+asyncpg://shortener:shortener@localhost:1/url_shortener"
DEAD_REDIS_URL = "redis://localhost:1"


def use_dead_redis() -> Redis:
    dead: Redis = Redis.from_url(DEAD_REDIS_URL)

    async def get_dead_redis() -> Redis:
        return dead

    app.dependency_overrides[get_redis] = get_dead_redis
    return dead


def use_dead_postgres() -> None:
    async def get_dead_db() -> AsyncIterator[AsyncSession]:
        dead = create_async_engine(DEAD_POSTGRES_URL)
        async with AsyncSession(dead) as session:
            yield session
        await dead.dispose()

    app.dependency_overrides[get_db] = get_dead_db


async def test_health_reports_postgres_and_redis_ok(client: AsyncClient) -> None:
    response = await client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"postgres": "ok", "redis": "ok"}


async def test_health_reports_redis_down(client: AsyncClient) -> None:
    dead = use_dead_redis()

    response = await client.get("/api/v1/health")
    await dead.aclose()

    assert response.status_code == 503
    assert response.json() == {"postgres": "ok", "redis": "down"}


async def test_health_reports_postgres_down(client: AsyncClient) -> None:
    use_dead_postgres()

    response = await client.get("/api/v1/health")

    assert response.status_code == 503
    assert response.json() == {"postgres": "down", "redis": "ok"}


async def test_health_reports_both_down(client: AsyncClient) -> None:
    dead_redis = use_dead_redis()
    use_dead_postgres()

    response = await client.get("/api/v1/health")
    await dead_redis.aclose()

    assert response.status_code == 503
    assert response.json() == {"postgres": "down", "redis": "down"}
