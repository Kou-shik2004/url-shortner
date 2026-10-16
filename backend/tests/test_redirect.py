# backend/tests/test_redirect.py
# HTTP tests for GET /api/v1/urls/{short_code}: 302 to the Destination URL, and 404.
from httpx import AsyncClient


async def test_short_link_redirects_to_destination_url(client: AsyncClient) -> None:
    created = await client.post("/api/v1/urls", json={"url": "https://example.com/some/long/path"})

    response = await client.get(f"/api/v1/urls/{created.json()['short_code']}")

    assert response.status_code == 302
    assert response.headers["location"] == "https://example.com/some/long/path"


async def test_unknown_short_code_is_not_found(client: AsyncClient) -> None:
    response = await client.get("/api/v1/urls/zzzzzzz")

    assert response.status_code == 404
