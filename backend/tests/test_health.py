# backend/tests/test_health.py
# Tests for GET /api/v1/health.
from httpx import AsyncClient


async def test_health_reports_postgres_and_redis_ok(client: AsyncClient) -> None:
    response = await client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"postgres": "ok", "redis": "ok"}
