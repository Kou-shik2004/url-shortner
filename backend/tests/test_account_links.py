# backend/tests/test_account_links.py
# Tests for ticket 06: Short Links owned by an Account (no Expiry), the list of the caller's
# Short Links, and the stats of one, with 404 for another Account's or an anonymous link.
# Expected values are literals from the spec and the ticket, never read from the app.
from datetime import UTC, datetime, timedelta

import jwt
import pytest
import time_machine
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.core.database import engine

URLS = "/api/v1/urls"
# Same value conftest.py gives the app as LINKS_PUBLIC_BASE_URL.
SHORT_LINK_PREFIX = "http://localhost:8000/api/v1/urls/"
PASSWORD = "correct-horse"


async def signup(client: AsyncClient, email: str) -> dict[str, str]:
    """Create an Account; return the Authorization header that signs in as it."""
    response = await client.post("/api/v1/auth/signup", json={"email": email, "password": PASSWORD})
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


async def shorten(client: AsyncClient, url: str, headers: dict[str, str] | None = None) -> str:
    """Create a Short Link (anonymous without headers); return its Short Code."""
    response = await client.post(URLS, json={"url": url}, headers=headers)
    assert response.status_code == 201
    return str(response.json()["short_code"])


def now_plus(**delta: float) -> datetime:
    return datetime.now(UTC) + timedelta(**delta)


def forged_token(secret: str, **claims: object) -> str:
    payload = {"sub": "1", "type": "access", "exp": now_plus(minutes=5), **claims}
    return jwt.encode(payload, secret, algorithm="HS256")


async def link_rows() -> int:
    async with engine.connect() as conn:
        return int(await conn.scalar(text("SELECT count(*) FROM link")) or 0)


# ---- create --------------------------------------------------------------------------------


async def test_short_link_created_with_a_token_never_expires(client: AsyncClient) -> None:
    account_a = await signup(client, "a@example.com")

    response = await client.post(URLS, json={"url": "https://example.com/a"}, headers=account_a)

    assert response.status_code == 201
    assert response.json()["expires_at"] is None


async def test_short_link_created_without_a_token_still_expires_after_10_days(
    client: AsyncClient,
) -> None:
    await signup(client, "a@example.com")  # an Account existing must not change anonymous links

    body = (await client.post(URLS, json={"url": "https://example.com/anon"})).json()

    created_at = datetime.fromisoformat(body["created_at"])
    assert datetime.fromisoformat(body["expires_at"]) == created_at + timedelta(days=10)


@pytest.mark.parametrize(
    "token",
    [
        "",
        "garbage",
        "a.b.c",
        # Signed with another secret.
        forged_token("some-other-secret-of-32-bytes-or-more!"),
        # Correctly signed, but its Account does not exist.
        forged_token("test-secret-test-secret-test-secret", sub="999999"),
    ],
)
async def test_create_with_a_rejected_token_is_401_not_anonymous(
    client: AsyncClient, token: str
) -> None:
    response = await client.post(
        URLS, json={"url": "https://example.com/a"}, headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}
    assert await link_rows() == 0


async def test_create_with_an_expired_access_token_is_401(client: AsyncClient) -> None:
    account_a = await signup(client, "a@example.com")

    # The access token lasts 15 minutes (spec).
    with time_machine.travel(now_plus(minutes=15, seconds=1), tick=False):
        response = await client.post(URLS, json={"url": "https://example.com/a"}, headers=account_a)

    assert response.status_code == 401
    assert await link_rows() == 0


async def test_account_short_link_still_redirects_after_30_days(client: AsyncClient) -> None:
    account_a = await signup(client, "a@example.com")
    code = await shorten(client, "https://example.com/forever", account_a)

    with time_machine.travel(now_plus(days=30), tick=False):
        response = await client.get(f"{URLS}/{code}")

    assert response.status_code == 302
    assert response.headers["location"] == "https://example.com/forever"


# ---- list ----------------------------------------------------------------------------------


async def test_list_shows_only_the_callers_short_links(client: AsyncClient) -> None:
    account_a = await signup(client, "a@example.com")
    account_b = await signup(client, "b@example.com")
    a_first = await shorten(client, "https://example.com/a1", account_a)
    a_second = await shorten(client, "https://example.com/a2", account_a)
    b_only = await shorten(client, "https://example.com/b1", account_b)
    await shorten(client, "https://example.com/anon")

    a_list = (await client.get(URLS, headers=account_a)).json()
    b_list = (await client.get(URLS, headers=account_b)).json()

    assert [item["short_code"] for item in a_list] == [a_second, a_first]
    assert [item["short_code"] for item in b_list] == [b_only]


async def test_list_item_has_the_spec_fields(client: AsyncClient) -> None:
    account_a = await signup(client, "a@example.com")
    created = (
        await client.post(URLS, json={"url": "https://example.com/a1"}, headers=account_a)
    ).json()
    code = created["short_code"]

    response = await client.get(URLS, headers=account_a)

    assert response.status_code == 200
    assert response.json() == [
        {
            "short_code": code,
            "short_url": SHORT_LINK_PREFIX + code,
            "destination_url": "https://example.com/a1",
            "created_at": created["created_at"],
            "click_count": 0,
        }
    ]


async def test_list_of_an_account_with_no_short_links_is_empty(client: AsyncClient) -> None:
    account_a = await signup(client, "a@example.com")
    await shorten(client, "https://example.com/anon")

    response = await client.get(URLS, headers=account_a)

    assert response.status_code == 200
    assert response.json() == []


async def test_list_is_ordered_by_created_at_newest_first(client: AsyncClient) -> None:
    account_a = await signup(client, "a@example.com")
    first = await shorten(client, "https://example.com/1", account_a)
    second = await shorten(client, "https://example.com/2", account_a)
    third = await shorten(client, "https://example.com/3", account_a)
    # Creation times that disagree with the insert order, so the order cannot come from it.
    async with engine.begin() as conn:
        for code, created_at in [
            (first, "2026-10-02T00:00:00Z"),
            (second, "2026-10-01T00:00:00Z"),
            (third, "2026-10-03T00:00:00Z"),
        ]:
            await conn.execute(
                text("UPDATE link SET created_at = :at WHERE short_code = :code"),
                {"at": datetime.fromisoformat(created_at), "code": code},
            )

    response = await client.get(URLS, headers=account_a)

    assert [item["short_code"] for item in response.json()] == [third, first, second]


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer garbage"}])
async def test_list_without_a_valid_token_is_401(
    client: AsyncClient, headers: dict[str, str]
) -> None:
    response = await client.get(URLS, headers=headers)

    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}


# ---- stats ---------------------------------------------------------------------------------


async def test_stats_of_own_short_link(client: AsyncClient) -> None:
    account_a = await signup(client, "a@example.com")
    created = (
        await client.post(URLS, json={"url": "https://example.com/a1"}, headers=account_a)
    ).json()
    code = created["short_code"]

    response = await client.get(f"{URLS}/{code}/stats", headers=account_a)

    assert response.status_code == 200
    assert response.json() == {
        "short_code": code,
        "short_url": SHORT_LINK_PREFIX + code,
        "destination_url": "https://example.com/a1",
        "created_at": created["created_at"],
        "click_count": 0,
    }


async def test_stats_returns_the_requested_short_link_not_another(client: AsyncClient) -> None:
    account_a = await signup(client, "a@example.com")
    first = await shorten(client, "https://example.com/first", account_a)
    second = await shorten(client, "https://example.com/second", account_a)

    first_stats = (await client.get(f"{URLS}/{first}/stats", headers=account_a)).json()
    second_stats = (await client.get(f"{URLS}/{second}/stats", headers=account_a)).json()

    assert first_stats["destination_url"] == "https://example.com/first"
    assert second_stats["destination_url"] == "https://example.com/second"


@pytest.mark.parametrize("owner", ["account_b", "anonymous", "unknown"])
async def test_stats_of_a_short_link_that_is_not_mine_is_404(
    client: AsyncClient, owner: str
) -> None:
    account_a = await signup(client, "a@example.com")
    account_b = await signup(client, "b@example.com")
    await shorten(client, "https://example.com/a1", account_a)
    code = {
        "account_b": await shorten(client, "https://example.com/b1", account_b),
        "anonymous": await shorten(client, "https://example.com/anon"),
        # Well formed (7 characters of 0-9a-zA-Z) but never created.
        "unknown": "zzzzzzz",
    }[owner]

    response = await client.get(f"{URLS}/{code}/stats", headers=account_a)

    assert response.status_code == 404
    assert response.json() == {"detail": "Short Link not found"}


@pytest.mark.parametrize("code", ["abc123", "abc12345", "abc-123", "abc 123"])
async def test_stats_with_a_malformed_short_code_is_422(client: AsyncClient, code: str) -> None:
    account_a = await signup(client, "a@example.com")

    response = await client.get(f"{URLS}/{code}/stats", headers=account_a)

    assert response.status_code == 422


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer garbage"}])
async def test_stats_without_a_valid_token_is_401(
    client: AsyncClient, headers: dict[str, str]
) -> None:
    account_a = await signup(client, "a@example.com")
    code = await shorten(client, "https://example.com/a1", account_a)

    response = await client.get(f"{URLS}/{code}/stats", headers=headers)

    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}


# ---- owner Account deleted -----------------------------------------------------------------


async def test_an_account_with_short_links_cannot_be_deleted(client: AsyncClient) -> None:
    """ON DELETE RESTRICT: the links (and their Redis copies) must be removed first."""
    account_a = await signup(client, "a@example.com")
    code = await shorten(client, "https://example.com/a1", account_a)

    with pytest.raises(IntegrityError):
        async with engine.begin() as conn:
            await conn.execute(text("DELETE FROM account WHERE email = 'a@example.com'"))

    response = await client.get(f"{URLS}/{code}/stats", headers=account_a)
    assert response.status_code == 200


async def test_an_account_without_short_links_can_be_deleted(client: AsyncClient) -> None:
    await signup(client, "a@example.com")
    await shorten(client, "https://example.com/anon")

    async with engine.begin() as conn:
        deleted = await conn.execute(text("DELETE FROM account WHERE email = 'a@example.com'"))

    assert deleted.rowcount == 1
