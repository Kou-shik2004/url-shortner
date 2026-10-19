# backend/tests/test_auth.py
# Tests for ticket 05: sign-up, login, /me, refresh with rotation, and logout; and for ticket 15:
# the same routes while the general Redis is down.
import asyncio
import logging
import os
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
import pytest
import time_machine
from httpx import ASGITransport, AsyncClient, Response
from redis.asyncio import Redis as AsyncRedis
from redis.exceptions import ConnectionError as RedisConnectionError
from sqlalchemy import text

from app.core.config import auth_settings
from app.core.database import engine
from app.core.redis import redis_client as redis
from app.main import app, create_app
from tests.conftest import dead_general_redis, use_general_redis

EMAIL = "creator@example.com"
PASSWORD = "correct-horse"
AUTH = "/api/v1/auth"
# The refresh cookie is Secure, and httpx only sends a Secure cookie over https.
REFRESH_COOKIE = "refresh_token"


@pytest.fixture
async def auth_client() -> AsyncIterator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="https://test") as client:
        yield client


async def signup(client: AsyncClient, email: str = EMAIL, password: str = PASSWORD) -> Response:
    return await client.post(f"{AUTH}/signup", json={"email": email, "password": password})


async def login(client: AsyncClient, email: str = EMAIL, password: str = PASSWORD) -> Response:
    # Form fields, because Swagger's Authorize box posts a form; its "username" is the email.
    return await client.post(f"{AUTH}/login", data={"username": email, "password": password})


async def me(client: AsyncClient, token: str) -> Response:
    return await client.get(f"{AUTH}/me", headers={"Authorization": f"Bearer {token}"})


def use_refresh_cookie(client: AsyncClient, token: str) -> None:
    """Make the client send exactly this refresh token, whatever the cookie jar holds."""
    client.cookies.clear()
    client.cookies.set(REFRESH_COOKIE, token, path=AUTH)


def now_plus(**delta: float) -> datetime:
    return datetime.now(UTC) + timedelta(**delta)


# ---- sign-up -------------------------------------------------------------------------------


async def test_signup_returns_access_token_and_refresh_cookie(auth_client: AsyncClient) -> None:
    response = await signup(auth_client)

    assert response.status_code == 201
    body = response.json()
    assert body["token_type"] == "bearer"
    # The access token works right away.
    assert (await me(auth_client, body["access_token"])).status_code == 200
    # Cookie attributes from the spec: httpOnly, Secure, SameSite=Lax, auth path, 7 days.
    cookie = response.headers["set-cookie"].lower()
    assert cookie.startswith(f"{REFRESH_COOKIE}=")
    assert "httponly" in cookie
    assert "secure" in cookie
    assert "samesite=lax" in cookie
    assert "path=/api/v1/auth" in cookie
    assert "max-age=604800" in cookie


async def test_refresh_token_is_not_in_the_response_body(auth_client: AsyncClient) -> None:
    response = await signup(auth_client)

    assert set(response.json()) == {"access_token", "token_type"}


async def test_password_is_stored_as_an_argon2_hash(auth_client: AsyncClient) -> None:
    await signup(auth_client)

    async with engine.connect() as conn:
        stored = await conn.scalar(text("SELECT password_hash FROM account"))
    assert stored != PASSWORD
    assert PASSWORD not in stored
    assert stored.startswith("$argon2")


async def test_signup_stores_email_in_lowercase(auth_client: AsyncClient) -> None:
    response = await signup(auth_client, email="Mixed.Case@Example.COM")

    assert (await me(auth_client, response.json()["access_token"])).json()["email"] == (
        "mixed.case@example.com"
    )


@pytest.mark.parametrize("second_email", ["creator@example.com", "CREATOR@example.com"])
async def test_signup_with_taken_email_in_any_case_is_409(
    auth_client: AsyncClient, second_email: str
) -> None:
    await signup(auth_client, email="creator@example.com")

    response = await signup(auth_client, email=second_email)

    assert response.status_code == 409
    assert response.json() == {"detail": "Email already registered"}


async def test_failed_signup_sets_no_cookie(auth_client: AsyncClient) -> None:
    await signup(auth_client)

    response = await signup(auth_client)

    assert "set-cookie" not in response.headers


@pytest.mark.parametrize(
    ("email", "password", "accepted"),
    [
        ("a@example.com", "x" * 8, True),
        ("a@example.com", "x" * 128, True),
        ("a@example.com", "x" * 7, False),
        ("a@example.com", "x" * 129, False),
        ("a@example.com", "", False),
        ("not-an-email", PASSWORD, False),
        ("a@", PASSWORD, False),
        ("", PASSWORD, False),
    ],
)
async def test_signup_input_limits(
    auth_client: AsyncClient, email: str, password: str, accepted: bool
) -> None:
    response = await signup(auth_client, email=email, password=password)

    assert response.status_code == (201 if accepted else 422)


@pytest.mark.parametrize(
    "body",
    [
        {"email": EMAIL},
        {"password": PASSWORD},
        {},
        {"email": 123, "password": PASSWORD},
        {"email": EMAIL, "password": 12345678},
        [EMAIL, PASSWORD],
    ],
)
async def test_signup_with_wrong_body_is_422(auth_client: AsyncClient, body: object) -> None:
    response = await auth_client.post(f"{AUTH}/signup", json=body)

    assert response.status_code == 422


async def test_signup_with_a_body_that_is_not_json_is_422(auth_client: AsyncClient) -> None:
    response = await auth_client.post(
        f"{AUTH}/signup", content="not json", headers={"Content-Type": "application/json"}
    )

    assert response.status_code == 422


# ---- login ---------------------------------------------------------------------------------


async def test_login_returns_access_token_and_refresh_cookie(auth_client: AsyncClient) -> None:
    await signup(auth_client)
    auth_client.cookies.clear()

    response = await login(auth_client)

    assert response.status_code == 200
    assert (await me(auth_client, response.json()["access_token"])).json()["email"] == EMAIL
    assert response.headers["set-cookie"].lower().startswith(f"{REFRESH_COOKIE}=")


async def test_login_ignores_email_case(auth_client: AsyncClient) -> None:
    await signup(auth_client, email="creator@example.com")

    response = await login(auth_client, email="Creator@EXAMPLE.com")

    assert response.status_code == 200


async def test_login_accepts_the_extra_fields_swagger_authorize_sends(
    auth_client: AsyncClient,
) -> None:
    await signup(auth_client)

    response = await auth_client.post(
        f"{AUTH}/login",
        data={"grant_type": "password", "username": EMAIL, "password": PASSWORD, "scope": ""},
    )

    assert response.status_code == 200


@pytest.mark.parametrize(
    "data",
    [{"username": EMAIL}, {"password": PASSWORD}, {}],
)
async def test_login_with_a_missing_field_is_422(
    auth_client: AsyncClient, data: dict[str, str]
) -> None:
    response = await auth_client.post(f"{AUTH}/login", data=data)

    assert response.status_code == 422


async def test_login_with_a_129_character_password_is_422_before_any_hashing(
    auth_client: AsyncClient,
) -> None:
    # Same cap as sign-up, so login cannot be used to make the server hash a huge input.
    assert (await login(auth_client, password="x" * 129)).status_code == 422
    assert (await login(auth_client, password="x" * 128)).status_code == 401


async def test_login_does_not_accept_a_json_body(auth_client: AsyncClient) -> None:
    await signup(auth_client)

    response = await auth_client.post(
        f"{AUTH}/login", json={"username": EMAIL, "password": PASSWORD}
    )

    assert response.status_code == 422


def test_swagger_authorize_box_is_a_username_and_password_form() -> None:
    schemes = create_app().openapi()["components"]["securitySchemes"]

    assert [scheme["flows"]["password"]["tokenUrl"] for scheme in schemes.values()] == [
        "/api/v1/auth/login"
    ]


async def test_wrong_password_and_unknown_email_get_the_same_401(auth_client: AsyncClient) -> None:
    await signup(auth_client)

    wrong_password = await login(auth_client, password="wrong-password")
    unknown_email = await login(auth_client, email="nobody@example.com")

    assert wrong_password.status_code == 401
    assert unknown_email.status_code == 401
    assert wrong_password.json() == {"detail": "Invalid email or password"}
    assert unknown_email.json() == wrong_password.json()
    assert "set-cookie" not in wrong_password.headers


async def test_login_checks_the_password_of_the_right_account(auth_client: AsyncClient) -> None:
    await signup(auth_client, email="a@example.com", password="password-of-a")
    await signup(auth_client, email="b@example.com", password="password-of-b")

    assert (await login(auth_client, "a@example.com", "password-of-b")).status_code == 401
    assert (await login(auth_client, "b@example.com", "password-of-b")).status_code == 200


# ---- /me -----------------------------------------------------------------------------------


async def test_me_returns_email_and_created_at(auth_client: AsyncClient) -> None:
    token = (await signup(auth_client)).json()["access_token"]

    response = await me(auth_client, token)

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"email", "created_at"}
    assert body["email"] == EMAIL
    created_at = datetime.fromisoformat(body["created_at"])
    assert abs(datetime.now(UTC) - created_at) < timedelta(seconds=30)


async def test_me_returns_the_account_of_the_token(auth_client: AsyncClient) -> None:
    token_a = (await signup(auth_client, email="a@example.com")).json()["access_token"]
    token_b = (await signup(auth_client, email="b@example.com")).json()["access_token"]

    assert (await me(auth_client, token_a)).json()["email"] == "a@example.com"
    assert (await me(auth_client, token_b)).json()["email"] == "b@example.com"


async def test_me_without_a_token_is_401(auth_client: AsyncClient) -> None:
    response = await auth_client.get(f"{AUTH}/me")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert response.json() == {"detail": "Not authenticated"}


def forged_token(secret: str, **claims: object) -> str:
    payload = {"sub": "1", "type": "access", "exp": now_plus(minutes=5), **claims}
    return jwt.encode(payload, secret, algorithm="HS256")


async def test_me_with_a_token_signed_by_another_secret_is_401(auth_client: AsyncClient) -> None:
    await signup(auth_client)

    response = await me(auth_client, forged_token("some-other-secret-of-32-bytes-or-more!"))

    assert response.status_code == 401


@pytest.mark.parametrize("token", ["", "garbage", "a.b.c"])
async def test_me_with_a_malformed_token_is_401(auth_client: AsyncClient, token: str) -> None:
    response = await auth_client.get(f"{AUTH}/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401


async def test_me_with_a_refresh_token_as_bearer_is_401(auth_client: AsyncClient) -> None:
    response = await signup(auth_client)
    refresh_token = response.cookies[REFRESH_COOKIE]

    assert (await me(auth_client, refresh_token)).status_code == 401


async def test_me_for_a_token_of_a_missing_account_is_401(auth_client: AsyncClient) -> None:
    token = forged_token(auth_settings.JWT_SECRET, sub="999999")

    assert (await me(auth_client, token)).status_code == 401


async def test_access_token_lasts_15_minutes(auth_client: AsyncClient) -> None:
    token = (await signup(auth_client)).json()["access_token"]

    with time_machine.travel(now_plus(minutes=14, seconds=59), tick=False):
        assert (await me(auth_client, token)).status_code == 200
    with time_machine.travel(now_plus(minutes=15, seconds=1), tick=False):
        assert (await me(auth_client, token)).status_code == 401


# ---- refresh -------------------------------------------------------------------------------


async def test_refresh_returns_a_new_access_token_and_a_rotated_cookie(
    auth_client: AsyncClient,
) -> None:
    first = await signup(auth_client)
    old_cookie = first.cookies[REFRESH_COOKIE]

    response = await auth_client.post(f"{AUTH}/refresh")

    assert response.status_code == 200
    assert (await me(auth_client, response.json()["access_token"])).json()["email"] == EMAIL
    new_cookie = response.cookies[REFRESH_COOKIE]
    assert new_cookie != old_cookie
    cookie_header = response.headers["set-cookie"].lower()
    assert "httponly" in cookie_header
    assert "path=/api/v1/auth" in cookie_header
    assert "max-age=604800" in cookie_header


async def test_rotated_refresh_token_can_be_used_again(auth_client: AsyncClient) -> None:
    await signup(auth_client)

    assert (await auth_client.post(f"{AUTH}/refresh")).status_code == 200
    assert (await auth_client.post(f"{AUTH}/refresh")).status_code == 200


async def test_reusing_an_old_refresh_token_is_401(auth_client: AsyncClient) -> None:
    old_cookie = (await signup(auth_client)).cookies[REFRESH_COOKIE]
    await auth_client.post(f"{AUTH}/refresh")

    use_refresh_cookie(auth_client, old_cookie)
    response = await auth_client.post(f"{AUTH}/refresh")

    assert response.status_code == 401
    assert "set-cookie" not in response.headers


async def test_refresh_without_a_cookie_is_401(auth_client: AsyncClient) -> None:
    response = await auth_client.post(f"{AUTH}/refresh")

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid refresh token"}
    # Only the Bearer check asks for a token; a bad refresh cookie is not fixed by sending one.
    assert "www-authenticate" not in response.headers


async def test_refresh_with_a_garbage_cookie_is_401(auth_client: AsyncClient) -> None:
    use_refresh_cookie(auth_client, "garbage")

    assert (await auth_client.post(f"{AUTH}/refresh")).status_code == 401


async def test_refresh_with_an_access_token_in_the_cookie_is_401(
    auth_client: AsyncClient,
) -> None:
    access_token = (await signup(auth_client)).json()["access_token"]

    use_refresh_cookie(auth_client, access_token)

    assert (await auth_client.post(f"{AUTH}/refresh")).status_code == 401


async def test_validly_signed_refresh_token_unknown_to_redis_is_401(
    auth_client: AsyncClient,
) -> None:
    await signup(auth_client)
    token = forged_token(auth_settings.JWT_SECRET, type="refresh", jti="never-stored")

    use_refresh_cookie(auth_client, token)

    assert (await auth_client.post(f"{AUTH}/refresh")).status_code == 401


async def test_refresh_token_lasts_7_days(auth_client: AsyncClient) -> None:
    cookie = (await signup(auth_client)).cookies[REFRESH_COOKIE]

    # Redis expiry uses the real clock, so only the token's own expiry is under test here.
    with time_machine.travel(now_plus(days=7, seconds=-1), tick=False):
        use_refresh_cookie(auth_client, cookie)
        assert (await auth_client.post(f"{AUTH}/refresh")).status_code == 200
    # That refresh rotated the token, so sign up again for a fresh one to age past 7 days.
    cookie = (await signup(auth_client, email="other@example.com")).cookies[REFRESH_COOKIE]
    with time_machine.travel(now_plus(days=7, seconds=1), tick=False):
        use_refresh_cookie(auth_client, cookie)
        assert (await auth_client.post(f"{AUTH}/refresh")).status_code == 401


async def test_refresh_keeps_the_account(auth_client: AsyncClient) -> None:
    await signup(auth_client, email="a@example.com")
    await signup(auth_client, email="b@example.com")  # the client's cookie is now B's

    response = await auth_client.post(f"{AUTH}/refresh")

    assert (await me(auth_client, response.json()["access_token"])).json()["email"] == (
        "b@example.com"
    )


# ---- logout --------------------------------------------------------------------------------


async def test_logout_is_204_and_clears_the_cookie(auth_client: AsyncClient) -> None:
    await signup(auth_client)

    response = await auth_client.post(f"{AUTH}/logout")

    assert response.status_code == 204
    cookie = response.headers["set-cookie"].lower()
    assert cookie.startswith(f"{REFRESH_COOKIE}=")
    assert "max-age=0" in cookie
    assert "path=/api/v1/auth" in cookie


async def test_refresh_token_stops_working_after_logout(auth_client: AsyncClient) -> None:
    cookie = (await signup(auth_client)).cookies[REFRESH_COOKIE]
    await auth_client.post(f"{AUTH}/logout")

    # A copied cookie, as an attacker would hold it.
    use_refresh_cookie(auth_client, cookie)
    response = await auth_client.post(f"{AUTH}/refresh")

    assert response.status_code == 401


async def test_logout_only_ends_that_session(auth_client: AsyncClient) -> None:
    await signup(auth_client)
    auth_client.cookies.clear()
    second_cookie = (await login(auth_client)).cookies[REFRESH_COOKIE]
    await auth_client.post(f"{AUTH}/logout")  # logs out the second session
    first_session_cookie = (await login(auth_client)).cookies[REFRESH_COOKIE]

    use_refresh_cookie(auth_client, first_session_cookie)
    assert (await auth_client.post(f"{AUTH}/refresh")).status_code == 200
    use_refresh_cookie(auth_client, second_cookie)
    assert (await auth_client.post(f"{AUTH}/refresh")).status_code == 401


@pytest.mark.parametrize("cookie", [None, "garbage"])
async def test_logout_without_a_valid_cookie_is_still_204(
    auth_client: AsyncClient, cookie: str | None
) -> None:
    if cookie is not None:
        use_refresh_cookie(auth_client, cookie)

    response = await auth_client.post(f"{AUTH}/logout")

    assert response.status_code == 204


# ---- refresh tokens in Redis ---------------------------------------------------------------
# The spec stores one key per live refresh token, ending after 7 days, so the keys are the
# behavior under test here (as the cache keys are in ticket 04).


async def refresh_keys() -> list[str]:
    return [key async for key in redis.scan_iter("refresh:*")]


async def test_each_refresh_token_is_stored_in_redis_for_7_days(auth_client: AsyncClient) -> None:
    await signup(auth_client)

    (key,) = await refresh_keys()
    # 604800 seconds is 7 days; a few seconds may already have passed.
    assert 604_790 <= await redis.ttl(key) <= 604_800


async def test_rotation_leaves_one_key_and_logout_leaves_none(auth_client: AsyncClient) -> None:
    await signup(auth_client)
    (first_key,) = await refresh_keys()

    await auth_client.post(f"{AUTH}/refresh")
    (second_key,) = await refresh_keys()
    assert second_key != first_key
    assert 604_790 <= await redis.ttl(second_key) <= 604_800

    await auth_client.post(f"{AUTH}/logout")
    assert await refresh_keys() == []


# ---- general Redis down (ticket 15) ----------------------------------------------------------
# A down general Redis costs only the refresh token, never sign-in: the access token needs no
# Redis. Refresh answers 503, because the cookie is still valid once Redis is back.

AUTH_LOGGER = "app.services.auth"


class SetFailsRedis(AsyncRedis):
    """The test general Redis, but every SET fails: Redis goes down between the GETDEL and the
    SET of a refresh."""

    async def set(self, *args: Any, **kwargs: Any) -> Any:
        raise RedisConnectionError("Redis went down")


async def test_login_works_without_a_refresh_cookie_when_the_general_redis_is_down(
    auth_client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    await signup(auth_client)
    auth_client.cookies.clear()
    use_general_redis(dead_general_redis())

    with caplog.at_level(logging.WARNING, logger=AUTH_LOGGER):
        response = await login(auth_client)

    assert response.status_code == 200
    assert "set-cookie" not in response.headers
    assert (await me(auth_client, response.json()["access_token"])).json()["email"] == EMAIL
    assert "signed in without a refresh token" in caplog.text


async def test_wrong_password_is_still_401_when_the_general_redis_is_down(
    auth_client: AsyncClient,
) -> None:
    await signup(auth_client)
    use_general_redis(dead_general_redis())

    response = await login(auth_client, password="wrong-horse")

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid email or password"}


async def test_signup_works_without_a_refresh_cookie_when_the_general_redis_is_down(
    auth_client: AsyncClient,
) -> None:
    use_general_redis(dead_general_redis())

    response = await signup(auth_client)

    assert response.status_code == 201
    assert "set-cookie" not in response.headers
    assert (await me(auth_client, response.json()["access_token"])).json()["email"] == EMAIL
    # Redis is back: the Account exists exactly once and signs in with a refresh cookie.
    app.dependency_overrides.clear()
    assert (await signup(auth_client)).status_code == 409
    again = await login(auth_client)
    assert again.status_code == 200
    assert REFRESH_COOKIE in again.cookies


async def test_refresh_is_503_when_the_general_redis_is_down_and_the_cookie_survives(
    auth_client: AsyncClient,
) -> None:
    await signup(auth_client)
    use_general_redis(dead_general_redis())

    response = await auth_client.post(f"{AUTH}/refresh")

    assert response.status_code == 503
    assert response.json() == {"detail": "Refresh is unavailable right now"}
    assert "set-cookie" not in response.headers
    # Redis is back: nothing was spent, so the same cookie still refreshes.
    app.dependency_overrides.clear()
    assert (await auth_client.post(f"{AUTH}/refresh")).status_code == 200


async def test_refresh_gives_an_access_token_but_no_cookie_when_redis_fails_after_the_getdel(
    auth_client: AsyncClient,
) -> None:
    cookie = (await signup(auth_client)).cookies[REFRESH_COOKIE]
    set_fails = SetFailsRedis.from_url(os.environ["TEST_REDIS_URL"], decode_responses=True)
    use_general_redis(set_fails)

    response = await auth_client.post(f"{AUTH}/refresh")

    assert response.status_code == 200
    assert "set-cookie" not in response.headers
    assert (await me(auth_client, response.json()["access_token"])).json()["email"] == EMAIL
    # The old token was spent by the GETDEL, so it is not accepted again.
    app.dependency_overrides.clear()
    use_refresh_cookie(auth_client, cookie)
    assert (await auth_client.post(f"{AUTH}/refresh")).status_code == 401
    await set_fails.aclose()


async def test_logout_is_204_and_clears_the_cookie_when_the_general_redis_is_down(
    auth_client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    await signup(auth_client)
    use_general_redis(dead_general_redis())

    with caplog.at_level(logging.WARNING, logger=AUTH_LOGGER):
        response = await auth_client.post(f"{AUTH}/logout")

    assert response.status_code == 204
    cookie = response.headers["set-cookie"].lower()
    assert cookie.startswith(f"{REFRESH_COOKIE}=")
    assert "max-age=0" in cookie
    assert "refresh token not revoked" in caplog.text


async def test_me_works_when_the_general_redis_is_down(auth_client: AsyncClient) -> None:
    token = (await signup(auth_client)).json()["access_token"]
    use_general_redis(dead_general_redis())

    response = await me(auth_client, token)

    assert response.status_code == 200
    assert response.json()["email"] == EMAIL


async def test_login_does_not_wait_forever_on_a_hung_general_redis(
    auth_client: AsyncClient, hung_redis: AsyncRedis
) -> None:
    await signup(auth_client)
    use_general_redis(hung_redis)

    # 2 s: far above a working login, so only a Redis call that never gives up fails this.
    response = await asyncio.wait_for(login(auth_client), timeout=2)

    assert response.status_code == 200
    assert "set-cookie" not in response.headers
