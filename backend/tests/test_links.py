# backend/tests/test_links.py
# HTTP tests for POST /api/v1/urls: success, validation errors and collision retry.
from datetime import datetime

import pytest
from httpx import AsyncClient

from app.core.config import settings
from app.services import links, short_code

URL = "https://example.com/some/long/path"


async def test_shorten_returns_short_link(client: AsyncClient) -> None:
    response = await client.post("/api/v1/urls", json={"url": URL})

    assert response.status_code == 201
    body = response.json()
    assert len(body["short_code"]) == 7
    assert body["short_url"] == f"{settings.public_base_url.rstrip('/')}/{body['short_code']}"
    assert body["destination_url"] == URL
    created_at = datetime.fromisoformat(body["created_at"])
    assert datetime.fromisoformat(body["expires_at"]) == created_at + links.ANONYMOUS_LIFETIME


async def test_same_destination_url_gets_different_short_codes(client: AsyncClient) -> None:
    first = await client.post("/api/v1/urls", json={"url": URL})
    second = await client.post("/api/v1/urls", json={"url": URL})

    assert first.json()["short_code"] != second.json()["short_code"]


@pytest.mark.parametrize(
    "url",
    [
        "javascript:alert(1)",
        "data:text/html,hello",
        "file:///etc/passwd",
        "ftp://example.com/file",
        "http://",
        "",
        "not a url",
        "https://example.com/" + "a" * 2048,
        f"{settings.public_base_url}/abc1234",
        f"{settings.public_base_url.rsplit(':', 1)[0]}/abc1234",
    ],
)
async def test_invalid_destination_url_is_rejected(client: AsyncClient, url: str) -> None:
    response = await client.post("/api/v1/urls", json={"url": url})

    assert response.status_code == 422


async def test_missing_url_is_rejected(client: AsyncClient) -> None:
    response = await client.post("/api/v1/urls", json={})

    assert response.status_code == 422


async def test_collision_is_retried_with_a_different_code(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = await client.post("/api/v1/urls", json={"url": URL})
    taken = first.json()["short_code"]
    real = short_code.generate_short_code
    calls = iter([taken])
    monkeypatch.setattr(
        short_code,
        "generate_short_code",
        lambda url, counter: next(calls, None) or real(url, counter),
    )

    second = await client.post("/api/v1/urls", json={"url": "https://example.com/other"})

    assert second.status_code == 201
    assert second.json()["short_code"] != taken
    redirect = await client.get(f"/api/v1/urls/{taken}")
    assert redirect.headers["location"] == URL


async def test_repeated_collision_fails_without_creating_a_duplicate(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = await client.post("/api/v1/urls", json={"url": URL})
    taken = first.json()["short_code"]
    monkeypatch.setattr(short_code, "generate_short_code", lambda url, counter: taken)

    second = await client.post("/api/v1/urls", json={"url": "https://example.com/other"})

    assert second.status_code == 500
    redirect = await client.get(f"/api/v1/urls/{taken}")
    assert redirect.headers["location"] == URL
