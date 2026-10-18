# backend/tests/test_links.py
# HTTP tests for POST /api/v1/urls: success, validation errors and collision retry.
# Expected values are literals from the spec, never read from the app or repeated from its code.
from datetime import datetime, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import text

from app.core.database import engine
from app.services.short_code import generate_short_code

URL = "https://example.com/some/long/path"
# Same value conftest.py gives the app as LINKS_PUBLIC_BASE_URL.
SHORT_LINK_PREFIX = "http://localhost:8000/api/v1/urls/"
# Exactly the spec's limit: the Destination URL may be at most 2048 characters.
URL_AT_LIMIT = "https://example.com/" + "a" * (2048 - len("https://example.com/"))


async def test_shorten_returns_short_link(client: AsyncClient) -> None:
    response = await client.post("/api/v1/urls", json={"url": URL})

    assert response.status_code == 201
    body = response.json()
    assert len(body["short_code"]) == 7
    assert body["short_url"] == SHORT_LINK_PREFIX + body["short_code"]
    assert body["destination_url"] == URL


async def test_anonymous_short_link_expires_exactly_10_days_after_creation(
    client: AsyncClient,
) -> None:
    response = await client.post("/api/v1/urls", json={"url": URL})

    body = response.json()
    created_at = datetime.fromisoformat(body["created_at"])
    assert datetime.fromisoformat(body["expires_at"]) == created_at + timedelta(days=10)


async def test_same_destination_url_gets_different_short_codes(client: AsyncClient) -> None:
    first = await client.post("/api/v1/urls", json={"url": URL})
    second = await client.post("/api/v1/urls", json={"url": URL})

    assert first.json()["short_code"] != second.json()["short_code"]


@pytest.mark.parametrize(
    "url",
    [
        "https://example.com/path?q=1&r=2",
        "http://example.com/",
        "HTTP://example.com/",
        "https://example.com:8443/path",
        "https://sub.example.co.uk/a/b/c",
        "https://notlocalhost/abc1234",
        "https://localhost.example.com/abc1234",
        "https://example.com/localhost",
        URL_AT_LIMIT,
    ],
)
async def test_valid_destination_url_is_accepted(client: AsyncClient, url: str) -> None:
    response = await client.post("/api/v1/urls", json={"url": url})

    assert response.status_code == 201


@pytest.mark.parametrize(
    "url",
    [
        # Schemes other than http and https.
        "javascript:alert(1)",
        "JAVASCRIPT:alert(1)",
        "data:text/html,hello",
        "file:///etc/passwd",
        "ftp://example.com/file",
        "mailto:someone@example.com",
        # Not a usable URL.
        "http://",
        "//example.com/path",
        "",
        " ",
        "not a url",
        # One character past the limit of 2048.
        URL_AT_LIMIT + "a",
        # This service's own domain (a Short Link could loop), in every spelling of the host.
        "http://localhost:8000/api/v1/urls/abc1234",
        "http://localhost/abc1234",
        "https://localhost/abc1234",
        "http://localhost:9999/abc1234",
        "https://LOCALHOST/abc1234",
        "https://localhost./abc1234",
    ],
)
async def test_invalid_destination_url_is_rejected(client: AsyncClient, url: str) -> None:
    response = await client.post("/api/v1/urls", json={"url": url})

    assert response.status_code == 422


@pytest.mark.parametrize(
    "body", [{}, {"url": None}, {"url": 123}, {"url": ["https://example.com"]}]
)
async def test_missing_or_non_string_url_is_rejected(client: AsyncClient, body: object) -> None:
    response = await client.post("/api/v1/urls", json=body)

    assert response.status_code == 422


async def test_body_that_is_not_json_is_rejected(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/urls", content="not json", headers={"content-type": "application/json"}
    )

    assert response.status_code == 422


async def test_rejected_destination_url_creates_no_short_link(
    client: AsyncClient, postgres_queries: list[str]
) -> None:
    await client.post("/api/v1/urls", json={"url": "javascript:alert(1)"})

    assert not any("INSERT" in statement for statement in postgres_queries)


OTHER_URL = "https://example.com/other"


async def occupy_next_short_codes(destination_url: str, count: int) -> list[str]:
    """Insert Short Links holding the codes the next `count` counter values will produce for
    `destination_url`, so creating it collides that many times. Each holds URL as Destination."""
    async with engine.begin() as conn:
        row = (
            await conn.execute(text("SELECT last_value, is_called FROM short_code_counter"))
        ).one()
        next_value = row.last_value + 1 if row.is_called else row.last_value
        codes = [generate_short_code(destination_url, next_value + n) for n in range(count)]
        for code in codes:
            await conn.execute(
                text("INSERT INTO link (short_code, destination_url) VALUES (:c, :u)"),
                {"c": code, "u": URL},
            )
    return codes


async def test_collision_is_retried_with_a_different_code(client: AsyncClient) -> None:
    (taken,) = await occupy_next_short_codes(OTHER_URL, 1)

    response = await client.post("/api/v1/urls", json={"url": OTHER_URL})

    assert response.status_code == 201
    assert response.json()["short_code"] != taken
    # The new Short Link works, and the old one still goes to its own Destination URL.
    redirect_new = await client.get(f"/api/v1/urls/{response.json()['short_code']}")
    assert redirect_new.headers["location"] == OTHER_URL
    redirect_old = await client.get(f"/api/v1/urls/{taken}")
    assert redirect_old.headers["location"] == URL


async def test_four_collisions_in_a_row_still_succeed(client: AsyncClient) -> None:
    # The spec bounds retries at 5 attempts: the 5th attempt is still made.
    await occupy_next_short_codes(OTHER_URL, 4)

    response = await client.post("/api/v1/urls", json={"url": OTHER_URL})

    assert response.status_code == 201


async def test_repeated_collision_fails_without_creating_a_duplicate(client: AsyncClient) -> None:
    taken = await occupy_next_short_codes(OTHER_URL, 5)

    response = await client.post("/api/v1/urls", json={"url": OTHER_URL})

    assert response.status_code == 500
    assert response.json() == {"detail": "Could not generate a unique Short Code"}
    async with engine.connect() as conn:
        assert await conn.scalar(text("SELECT count(*) FROM link")) == 5
    for code in taken:
        redirect = await client.get(f"/api/v1/urls/{code}")
        assert redirect.headers["location"] == URL
