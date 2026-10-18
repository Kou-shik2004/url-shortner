# backend/tests/test_redirect.py
# HTTP tests for GET /api/v1/urls/{short_code}: 302 to the Destination URL, 404, 410 at Expiry,
# and 422 for a malformed Short Code.
# The Expiry moment is stated here as created_at + 10 days (the spec), never read from the response.
from datetime import datetime, timedelta

import pytest
import time_machine
from httpx import AsyncClient

TEN_DAYS = timedelta(days=10)


async def _create(client: AsyncClient, url: str) -> tuple[str, datetime]:
    """Create a Short Link; return its Short Code and creation time."""
    body = (await client.post("/api/v1/urls", json={"url": url})).json()
    return body["short_code"], datetime.fromisoformat(body["created_at"])


@pytest.mark.parametrize(
    "url",
    [
        "https://example.com/some/long/path",
        "https://example.com/search?q=a+b&lang=en",
        "https://example.com/page#section-2",
        "https://example.com:8443/path",
        "https://example.com/caf%C3%A9",
    ],
)
async def test_short_link_redirects_to_destination_url(client: AsyncClient, url: str) -> None:
    code, _ = await _create(client, url)

    response = await client.get(f"/api/v1/urls/{code}")

    assert response.status_code == 302
    assert response.headers["location"] == url


async def test_each_short_link_redirects_to_its_own_destination_url(client: AsyncClient) -> None:
    first, _ = await _create(client, "https://example.com/first")
    second, _ = await _create(client, "https://example.com/second")

    first_response = await client.get(f"/api/v1/urls/{first}")
    second_response = await client.get(f"/api/v1/urls/{second}")

    assert first_response.headers["location"] == "https://example.com/first"
    assert second_response.headers["location"] == "https://example.com/second"


async def test_unknown_short_code_is_not_found(client: AsyncClient) -> None:
    response = await client.get("/api/v1/urls/zzzzzzz")

    assert response.status_code == 404
    assert response.json() == {"detail": "Short Link not found"}


async def test_short_code_is_case_sensitive(client: AsyncClient) -> None:
    code, _ = await _create(client, "https://example.com/page")
    other_case = code.swapcase()

    response = await client.get(f"/api/v1/urls/{other_case}")

    assert response.status_code == 404


async def test_short_link_works_just_before_expiry(client: AsyncClient) -> None:
    code, created_at = await _create(client, "https://example.com/page")

    with time_machine.travel(created_at + TEN_DAYS - timedelta(seconds=1), tick=False):
        response = await client.get(f"/api/v1/urls/{code}")

    assert response.status_code == 302
    assert response.headers["location"] == "https://example.com/page"


async def test_short_link_is_gone_at_the_moment_of_expiry(client: AsyncClient) -> None:
    code, created_at = await _create(client, "https://example.com/page")

    with time_machine.travel(created_at + TEN_DAYS, tick=False):
        response = await client.get(f"/api/v1/urls/{code}")

    assert response.status_code == 410
    assert response.json() == {"detail": "Short Link expired"}


async def test_short_link_stays_gone_after_expiry(client: AsyncClient) -> None:
    code, created_at = await _create(client, "https://example.com/page")

    with time_machine.travel(created_at + TEN_DAYS + timedelta(days=1), tick=False):
        response = await client.get(f"/api/v1/urls/{code}")

    assert response.status_code == 410


async def test_expired_short_link_is_not_the_same_as_an_unknown_one(client: AsyncClient) -> None:
    code, created_at = await _create(client, "https://example.com/page")

    with time_machine.travel(created_at + TEN_DAYS, tick=False):
        expired = await client.get(f"/api/v1/urls/{code}")
    unknown = await client.get("/api/v1/urls/zzzzzzz")

    assert (expired.status_code, unknown.status_code) == (410, 404)


@pytest.mark.parametrize(
    "bad_code",
    ["abc", "toolong12", "abc-123", "abc 123", "abcdef!", "abcdef", "abcdéfg", "%00abcde"],
)
async def test_malformed_short_code_is_rejected(client: AsyncClient, bad_code: str) -> None:
    response = await client.get(f"/api/v1/urls/{bad_code}")

    assert response.status_code == 422


async def test_malformed_short_code_never_reaches_postgres(
    client: AsyncClient, postgres_queries: list[str]
) -> None:
    await client.get("/api/v1/urls/abc-123")

    assert postgres_queries == []
