# backend/tests/test_ratelimit.py
# Tests for ticket 10: every route is rate limited per client (an Account when a valid token is
# sent, otherwise an IP), with separate budgets per route group, 429 + Retry-After, a sliding
# window, a trusted client IP, and fail-open when the general Redis is down.
import logging
import time

import pytest
from fastapi import Request
from fastapi.routing import APIRoute, _IncludedRouter
from httpx import AsyncClient, Response
from limits import WindowStats
from redis.asyncio import Redis as AsyncRedis

from app.constants.ratelimit import Group
from app.core.config import RateLimitConfig
from app.exceptions.ratelimit import RateLimited
from app.main import app
from app.services import ratelimit as ratelimit_service
from tests.conftest import (
    SetLimits,
    age_rate_limits,
    client_from,
    dead_general_redis,
    use_rate_limiter_on,
)

API = "/api/v1"
HEALTH = f"{API}/health"
CREDENTIALS = {"password": "correct-horse"}


async def signup_token(client: AsyncClient, email: str) -> str:
    response = await client.post(f"{API}/auth/signup", json={"email": email, **CREDENTIALS})
    assert response.status_code == 201
    token: str = response.json()["access_token"]
    return token


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def test_default_group_allows_the_limit_then_answers_429_with_retry_after(
    limits: SetLimits,
) -> None:
    limits(DEFAULT=3)
    async with client_from("203.0.113.5") as client:
        for _ in range(3):
            assert (await client.get(HEALTH)).status_code == 200
        response = await client.get(HEALTH)

    assert response.status_code == 429
    assert response.json() == {"detail": "Too many requests"}
    # A fresh burst frees up when its window ends: 60 s (rounded up from a few ms under).
    assert response.headers["Retry-After"] == "60"


async def test_each_ip_has_its_own_budget(limits: SetLimits) -> None:
    limits(DEFAULT=2)
    async with client_from("203.0.113.5") as first, client_from("203.0.113.6") as second:
        assert (await first.get(HEALTH)).status_code == 200
        assert (await first.get(HEALTH)).status_code == 200
        assert (await first.get(HEALTH)).status_code == 429
        assert (await second.get(HEALTH)).status_code == 200


async def test_two_accounts_behind_one_ip_have_separate_budgets(limits: SetLimits) -> None:
    async with client_from("203.0.113.5") as client:
        alice = await signup_token(client, "alice@example.com")
        bob = await signup_token(client, "bob@example.com")
        limits(DEFAULT=2)

        for _ in range(2):
            assert (await client.get(f"{API}/auth/me", headers=bearer(alice))).status_code == 200
        assert (await client.get(f"{API}/auth/me", headers=bearer(alice))).status_code == 429

        assert (await client.get(f"{API}/auth/me", headers=bearer(bob))).status_code == 200
        # The IP's own anonymous budget is untouched by either Account.
        assert (await client.get(HEALTH)).status_code == 200


# ---- route groups ---------------------------------------------------------------------------


async def shorten(client: AsyncClient, token: str | None = None) -> Response:
    headers = bearer(token) if token is not None else {}
    return await client.post(f"{API}/urls", json={"url": "https://example.com/a"}, headers=headers)


async def bad_login(
    client: AsyncClient, email: str = "nobody@example.com", **headers: str
) -> Response:
    return await client.post(
        f"{API}/auth/login", data={"username": email, "password": "wrong-password"}, headers=headers
    )


async def test_anonymous_shorten_has_its_own_limit(limits: SetLimits) -> None:
    limits(SHORTEN_ANONYMOUS=2)
    async with client_from("203.0.113.5") as client:
        assert (await shorten(client)).status_code == 201
        assert (await shorten(client)).status_code == 201
        assert (await shorten(client)).status_code == 429


async def test_account_shorten_uses_the_account_limit_not_the_anonymous_one(
    limits: SetLimits,
) -> None:
    limits(SHORTEN_ANONYMOUS=1, SHORTEN_ACCOUNT=3)
    async with client_from("203.0.113.5") as client:
        token = await signup_token(client, "alice@example.com")
        for _ in range(3):
            assert (await shorten(client, token)).status_code == 201
        assert (await shorten(client, token)).status_code == 429
        # The same IP, anonymous, still has its own (smaller) budget.
        assert (await shorten(client)).status_code == 201
        assert (await shorten(client)).status_code == 429


async def test_a_rejected_token_is_counted_by_ip_and_the_route_still_answers_401(
    limits: SetLimits,
) -> None:
    limits(SHORTEN_ANONYMOUS=2)
    async with client_from("203.0.113.5") as client:
        assert (await shorten(client, "not-a-token")).status_code == 401
        assert (await shorten(client, "not-a-token")).status_code == 401
        assert (await shorten(client, "not-a-token")).status_code == 429


async def test_login_is_limited_per_ip_and_independent_of_other_groups(limits: SetLimits) -> None:
    limits(LOGIN=2)
    async with client_from("203.0.113.5") as client:
        assert (await bad_login(client)).status_code == 401
        assert (await bad_login(client)).status_code == 401
        blocked = await bad_login(client)
        assert blocked.status_code == 429
        assert blocked.headers["Retry-After"] == "60"
        # Other groups of the same IP are untouched.
        assert (await shorten(client)).status_code == 201
        assert (await client.get(HEALTH)).status_code == 200
    async with client_from("203.0.113.6") as other:
        assert (await bad_login(other)).status_code == 401


async def bad_login_from(ip: str, email: str) -> Response:
    async with client_from(ip) as client:
        return await bad_login(client, email)


async def test_login_is_limited_per_email_across_ips(limits: SetLimits) -> None:
    limits(LOGIN_EMAIL=2)
    assert (await bad_login_from("203.0.113.1", "alice@example.com")).status_code == 401
    assert (await bad_login_from("203.0.113.2", "alice@example.com")).status_code == 401
    assert (await bad_login_from("203.0.113.3", "alice@example.com")).status_code == 429
    # Another email from a fresh IP is not affected.
    assert (await bad_login_from("203.0.113.4", "bob@example.com")).status_code == 401


async def test_login_email_limit_ignores_the_case_of_the_email(limits: SetLimits) -> None:
    limits(LOGIN_EMAIL=2)
    assert (await bad_login_from("203.0.113.1", "Alice@Example.com")).status_code == 401
    assert (await bad_login_from("203.0.113.2", "alice@example.com")).status_code == 401
    assert (await bad_login_from("203.0.113.3", "ALICE@EXAMPLE.COM")).status_code == 429


async def test_login_without_a_username_is_422_not_a_server_error() -> None:
    async with client_from("203.0.113.5") as client:
        form = await client.post(f"{API}/auth/login", data={"password": "x"})
        as_json = await client.post(f"{API}/auth/login", json={"username": "a@b.co"})
    assert form.status_code == 422
    assert as_json.status_code == 422


async def test_signup_is_limited_per_ip(limits: SetLimits) -> None:
    limits(SIGNUP=2)
    async with client_from("203.0.113.5") as client:
        await signup_token(client, "a@example.com")
        await signup_token(client, "b@example.com")
        blocked = await client.post(
            f"{API}/auth/signup", json={"email": "c@example.com", **CREDENTIALS}
        )
        assert blocked.status_code == 429
    async with client_from("203.0.113.6") as other:
        await signup_token(other, "d@example.com")


async def test_a_token_does_not_give_signup_a_budget_of_its_own(limits: SetLimits) -> None:
    limits(SIGNUP=2)
    async with client_from("203.0.113.5") as client:
        token = await signup_token(client, "a@example.com")
        second = await client.post(
            f"{API}/auth/signup",
            json={"email": "b@example.com", **CREDENTIALS},
            headers=bearer(token),
        )
        third = await client.post(
            f"{API}/auth/signup",
            json={"email": "c@example.com", **CREDENTIALS},
            headers=bearer(token),
        )
    assert second.status_code == 201
    assert third.status_code == 429


async def test_a_token_does_not_give_login_a_budget_of_its_own(limits: SetLimits) -> None:
    limits(LOGIN=2)
    async with client_from("203.0.113.5") as client:
        token = await signup_token(client, "a@example.com")
        assert (await bad_login(client, Authorization=f"Bearer {token}")).status_code == 401
        assert (await bad_login(client, Authorization=f"Bearer {token}")).status_code == 401
        assert (await bad_login(client, Authorization=f"Bearer {token}")).status_code == 429


async def test_redirect_has_its_own_limit(limits: SetLimits) -> None:
    limits(REDIRECT=2)
    async with client_from("203.0.113.5") as client:
        code = (await shorten(client)).json()["short_code"]
        for _ in range(2):
            assert (await client.get(f"{API}/urls/{code}")).status_code == 302
        assert (await client.get(f"{API}/urls/{code}")).status_code == 429


# ---- the client's IP ------------------------------------------------------------------------

SECRET = "proxy-secret-for-tests"
FROM_PROXY = {"x-origin-secret": SECRET}


async def test_forwarded_for_is_ignored_when_no_proxy_secret_is_configured(
    limits: SetLimits,
) -> None:
    limits(DEFAULT=1)
    async with client_from("10.0.0.1") as client:
        first = await client.get(HEALTH, headers={"x-forwarded-for": "198.51.100.1"})
        second = await client.get(HEALTH, headers={"x-forwarded-for": "198.51.100.2"})
    assert (first.status_code, second.status_code) == (200, 429)


async def test_forwarded_for_is_ignored_with_a_wrong_proxy_secret(limits: SetLimits) -> None:
    limits(DEFAULT=1, PROXY_SECRET=SECRET)
    async with client_from("10.0.0.1") as client:
        first = await client.get(
            HEALTH, headers={"x-forwarded-for": "198.51.100.1", "x-origin-secret": "wrong"}
        )
        second = await client.get(
            HEALTH, headers={"x-forwarded-for": "198.51.100.2", "x-origin-secret": "wrong"}
        )
        no_secret = await client.get(HEALTH, headers={"x-forwarded-for": "198.51.100.3"})
    assert (first.status_code, second.status_code, no_secret.status_code) == (200, 429, 429)


async def test_forwarded_for_names_the_visitor_when_the_proxy_secret_matches(
    limits: SetLimits,
) -> None:
    limits(DEFAULT=1, PROXY_SECRET=SECRET)
    async with client_from("10.0.0.1", **FROM_PROXY) as proxy:
        visitor_a = await proxy.get(HEALTH, headers={"x-forwarded-for": "198.51.100.1"})
        visitor_b = await proxy.get(HEALTH, headers={"x-forwarded-for": "198.51.100.2"})
        visitor_a_again = await proxy.get(HEALTH, headers={"x-forwarded-for": "198.51.100.1"})
    assert [r.status_code for r in (visitor_a, visitor_b, visitor_a_again)] == [200, 200, 429]


async def test_only_the_first_forwarded_address_is_the_visitor(limits: SetLimits) -> None:
    limits(DEFAULT=1, PROXY_SECRET=SECRET)
    async with client_from("10.0.0.1", **FROM_PROXY) as proxy:
        first = await proxy.get(HEALTH, headers={"x-forwarded-for": "198.51.100.1, 172.16.0.9"})
        # Same Visitor behind a different later hop: still the same counter.
        again = await proxy.get(HEALTH, headers={"x-forwarded-for": "198.51.100.1, 172.16.0.77"})
    assert (first.status_code, again.status_code) == (200, 429)


async def test_a_trusted_request_without_forwarded_for_counts_as_the_proxy_itself(
    limits: SetLimits,
) -> None:
    limits(DEFAULT=1, PROXY_SECRET=SECRET)
    async with client_from("10.0.0.1", **FROM_PROXY) as proxy:
        assert (await proxy.get(HEALTH)).status_code == 200
        assert (await proxy.get(HEALTH)).status_code == 429


async def test_a_secret_with_non_ascii_bytes_is_just_wrong(limits: SetLimits) -> None:
    limits(DEFAULT=1, PROXY_SECRET=SECRET)
    headers = [(b"x-origin-secret", "é".encode()), (b"x-forwarded-for", b"198.51.100.1")]
    async with client_from("10.0.0.1") as client:
        first = await client.get(HEALTH, headers=headers)
        second = await client.get(HEALTH, headers=headers)
    assert (first.status_code, second.status_code) == (200, 429)


async def health_status_from(ip: str) -> int:
    async with client_from(ip) as client:
        return (await client.get(HEALTH)).status_code


async def test_ipv6_addresses_of_one_slash_64_share_a_counter(limits: SetLimits) -> None:
    limits(DEFAULT=1)
    assert await health_status_from("2001:db8:1:2::1") == 200
    assert await health_status_from("2001:db8:1:2:ffff::9") == 429
    assert await health_status_from("2001:db8:1:3::1") == 200


async def test_an_ipv4_address_in_ipv6_form_counts_as_that_ipv4_address(limits: SetLimits) -> None:
    limits(DEFAULT=1)
    assert await health_status_from("::ffff:203.0.113.5") == 200
    assert await health_status_from("203.0.113.5") == 429
    # Not lumped together with every other mapped address.
    assert await health_status_from("::ffff:203.0.113.6") == 200


def test_a_request_without_a_client_address_gets_a_shared_counter_instead_of_a_crash() -> None:
    request = Request({"type": "http", "headers": [], "client": None})
    assert ratelimit_service.client_ip(request) == "unknown"


# ---- the sliding window ---------------------------------------------------------------------


async def test_the_full_budget_is_back_after_two_windows(limits: SetLimits) -> None:
    limits(DEFAULT=3)
    async with client_from("203.0.113.5") as client:
        for _ in range(3):
            assert (await client.get(HEALTH)).status_code == 200
        assert (await client.get(HEALTH)).status_code == 429

        await age_rate_limits(120)

        for _ in range(3):
            assert (await client.get(HEALTH)).status_code == 200
        assert (await client.get(HEALTH)).status_code == 429


async def test_a_burst_at_the_window_boundary_cannot_get_twice_the_limit(limits: SetLimits) -> None:
    limits(DEFAULT=3)
    async with client_from("203.0.113.5") as client:
        for _ in range(3):
            assert (await client.get(HEALTH)).status_code == 200

        # 61 s later the first window is over, but its 3 requests still weigh 3 * 59/60 = 2.95
        # (rounded down to 2), so only 1 more fits. A fixed window would allow all 3 again.
        await age_rate_limits(61)

        assert (await client.get(HEALTH)).status_code == 200
        blocked = await client.get(HEALTH)
        assert blocked.status_code == 429
        # The next request fits when the 3 old ones weigh under 2, i.e. 40 s of their 60 are left:
        # 59 - 40 = 19 s from now.
        assert blocked.headers["Retry-After"] == "19"


async def test_retry_after_is_at_least_one_second() -> None:
    class DeniedAtOnce:
        async def hit(self, *_: object) -> bool:
            return False

        async def get_window_stats(self, *_: object) -> WindowStats:
            return WindowStats(reset_time=time.time() - 5, remaining=0)

    with pytest.raises(RateLimited) as error:
        await ratelimit_service.enforce(DeniedAtOnce(), Group.DEFAULT, "ip:x", 1)  # type: ignore[arg-type]
    assert error.value.headers == {"Retry-After": "1"}


# ---- the general Redis is down --------------------------------------------------------------


async def test_a_dead_general_redis_does_not_stop_requests(
    caplog: pytest.LogCaptureFixture,
) -> None:
    use_rate_limiter_on(dead_general_redis())
    async with client_from("203.0.113.5") as client:
        with caplog.at_level(logging.WARNING, logger="app.services.ratelimit"):
            response = await shorten(client)
    assert response.status_code == 201
    assert "general Redis unavailable" in caplog.text


async def test_a_hung_general_redis_does_not_stop_requests(hung_redis: AsyncRedis) -> None:
    use_rate_limiter_on(hung_redis)
    async with client_from("203.0.113.5") as client:
        assert (await shorten(client)).status_code == 201


# ---- every route ----------------------------------------------------------------------------

# What each route answers by itself to an anonymous caller, until the limit is crossed.
LIMITED_BY_DEFAULT = [
    ("GET", f"{API}/health", 200),
    ("GET", f"{API}/auth/me", 401),
    ("POST", f"{API}/auth/refresh", 401),
    ("POST", f"{API}/auth/logout", 204),
    ("GET", f"{API}/urls", 401),
    ("GET", f"{API}/urls/abcDEF1/stats", 401),
    ("DELETE", f"{API}/urls/abcDEF1", 401),
]


@pytest.mark.parametrize(("method", "path", "own_answer"), LIMITED_BY_DEFAULT)
async def test_every_other_route_shares_the_default_limit(
    limits: SetLimits, method: str, path: str, own_answer: int
) -> None:
    limits(DEFAULT=2)
    async with client_from("203.0.113.5") as client:
        assert (await client.request(method, path)).status_code == own_answer
        assert (await client.request(method, path)).status_code == own_answer
        assert (await client.request(method, path)).status_code == 429


def test_every_route_has_a_rate_limit() -> None:
    # 11 = 5 auth + 1 health + 5 links. A new route fails this test until it has a limiter.
    # FastAPI 0.143 keeps each included router's routes behind an _IncludedRouter wrapper.
    api_routes = [
        route
        for included in app.routes
        if isinstance(included, _IncludedRouter)
        for route in included.original_router.routes
        if isinstance(route, APIRoute)
    ]
    unlimited = [
        f"{sorted(r.methods or [])} {r.path}"
        for r in api_routes
        if not any(
            d.call is not None and d.call.__module__ == "app.dependencies.ratelimit"
            for d in r.dependant.dependencies
        )
    ]
    assert len(api_routes) == 11
    assert unlimited == []


async def test_a_limited_request_never_reaches_postgres(
    limits: SetLimits, postgres_queries: list[str]
) -> None:
    limits(SHORTEN_ANONYMOUS=1)
    async with client_from("203.0.113.5") as client:
        assert (await shorten(client)).status_code == 201
        postgres_queries.clear()
        assert (await shorten(client)).status_code == 429
    assert postgres_queries == []


# ---- settings -------------------------------------------------------------------------------


async def test_a_token_sent_under_another_scheme_is_not_an_account(limits: SetLimits) -> None:
    limits(SHORTEN_ANONYMOUS=1, SHORTEN_ACCOUNT=30)
    async with client_from("203.0.113.5") as client:
        token = await signup_token(client, "alice@example.com")
        headers = {"Authorization": f"Basic {token}"}
        first = await client.post(
            f"{API}/urls", json={"url": "https://example.com/a"}, headers=headers
        )
        second = await client.post(
            f"{API}/urls", json={"url": "https://example.com/a"}, headers=headers
        )
    # Not Bearer, so the route sees an anonymous request, and so does the limiter.
    assert (first.status_code, second.status_code) == (201, 429)


def test_default_limits_are_the_ones_in_the_spec(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in RateLimitConfig.model_fields:
        monkeypatch.delenv(f"RATELIMIT_{name}", raising=False)
    config = RateLimitConfig()
    assert config.model_dump() == {
        "REDIRECT": 1000,
        "SHORTEN_ANONYMOUS": 10,
        "SHORTEN_ACCOUNT": 30,
        "LOGIN": 5,
        "LOGIN_EMAIL": 10,
        "SIGNUP": 3,
        "DEFAULT": 60,
        "PROXY_SECRET": None,
    }


def test_limits_are_read_from_ratelimit_environment_variables(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("RATELIMIT_LOGIN", "7")
    monkeypatch.setenv("RATELIMIT_PROXY_SECRET", "abc")
    config = RateLimitConfig()
    assert (config.LOGIN, config.PROXY_SECRET) == (7, "abc")


async def test_an_empty_proxy_secret_is_the_same_as_none(limits: SetLimits) -> None:
    limits(DEFAULT=1, PROXY_SECRET="")
    async with client_from("10.0.0.1") as client:
        first = await client.get(HEALTH, headers={"x-forwarded-for": "198.51.100.1"})
        second = await client.get(HEALTH, headers={"x-forwarded-for": "198.51.100.2"})
    assert (first.status_code, second.status_code) == (200, 429)
