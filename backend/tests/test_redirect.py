# backend/tests/test_redirect.py
# HTTP tests for GET /api/v1/urls/{short_code}: 302 to the Destination URL, 404, 410 at Expiry,
# and 422 for a malformed Short Code.
from datetime import datetime, timedelta

import pytest
import time_machine
from httpx import AsyncClient


async def test_short_link_redirects_to_destination_url(client: AsyncClient) -> None:
    created = await client.post("/api/v1/urls", json={"url": "https://example.com/some/long/path"})

    response = await client.get(f"/api/v1/urls/{created.json()['short_code']}")

    assert response.status_code == 302
    assert response.headers["location"] == "https://example.com/some/long/path"


async def test_unknown_short_code_is_not_found(client: AsyncClient) -> None:
    response = await client.get("/api/v1/urls/zzzzzzz")

    assert response.status_code == 404


async def test_short_link_works_just_before_expiry(client: AsyncClient) -> None:
    created = await client.post("/api/v1/urls", json={"url": "https://example.com/page"})
    expires_at = datetime.fromisoformat(created.json()["expires_at"])

    with time_machine.travel(expires_at - timedelta(minutes=1), tick=False):
        response = await client.get(f"/api/v1/urls/{created.json()['short_code']}")

    assert response.status_code == 302
    assert response.headers["location"] == "https://example.com/page"


async def test_short_link_is_gone_at_the_moment_of_expiry(client: AsyncClient) -> None:
    created = await client.post("/api/v1/urls", json={"url": "https://example.com/page"})
    expires_at = datetime.fromisoformat(created.json()["expires_at"])

    with time_machine.travel(expires_at, tick=False):
        response = await client.get(f"/api/v1/urls/{created.json()['short_code']}")

    assert response.status_code == 410


async def test_short_link_stays_gone_after_expiry(client: AsyncClient) -> None:
    created = await client.post("/api/v1/urls", json={"url": "https://example.com/page"})
    expires_at = datetime.fromisoformat(created.json()["expires_at"])

    with time_machine.travel(expires_at + timedelta(days=1), tick=False):
        response = await client.get(f"/api/v1/urls/{created.json()['short_code']}")

    assert response.status_code == 410


@pytest.mark.parametrize("bad_code", ["abc", "toolong12", "abc-123", "abc 123", "abcdef!"])
async def test_malformed_short_code_is_rejected(client: AsyncClient, bad_code: str) -> None:
    response = await client.get(f"/api/v1/urls/{bad_code}")

    assert response.status_code == 422
