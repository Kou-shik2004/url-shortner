from httpx import AsyncClient


async def test_health_reports_postgres_and_redis_ok(client: AsyncClient) -> None:
    response = await client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"postgres": "ok", "redis": "ok"}
