# backend/tests/test_origin_lock.py
# The origin lock (ticket 13, ADR 0004): when RATELIMIT_PROXY_SECRET is set, only a request that
# carries it (from Vercel) may use the API. A request sent straight to the host's own address
# (Render) arrives from one of the host's many front-door addresses, so its per-IP limits would
# never build up: seen live, 70 direct requests were never refused. Health stays open for the
# host's own probe.
import pytest
from fastapi.routing import APIRoute, _IncludedRouter

from app.main import app
from tests.conftest import SetLimits, client_from

API = "/api/v1"
SECRET = "origin-lock-secret-for-tests"
FROM_PROXY = {"x-origin-secret": SECRET}
FORBIDDEN = {"detail": "Forbidden"}

# Every route except health: (method, path). The request body is not needed: the lock answers
# before the route reads it.
LOCKED = [
    ("POST", f"{API}/auth/signup"),
    ("POST", f"{API}/auth/login"),
    ("POST", f"{API}/auth/refresh"),
    ("POST", f"{API}/auth/logout"),
    ("GET", f"{API}/auth/me"),
    ("POST", f"{API}/urls"),
    ("GET", f"{API}/urls"),
    ("GET", f"{API}/urls/abcdefg/stats"),
    ("DELETE", f"{API}/urls/abcdefg"),
    ("GET", f"{API}/urls/abcdefg"),
]


@pytest.mark.parametrize(("method", "path"), LOCKED)
async def test_a_request_without_the_secret_is_refused(
    limits: SetLimits, method: str, path: str
) -> None:
    limits(PROXY_SECRET=SECRET)
    async with client_from("10.0.0.1") as client:
        response = await client.request(method, path)
    assert (response.status_code, response.json()) == (403, FORBIDDEN)


@pytest.mark.parametrize(("method", "path"), LOCKED)
async def test_a_request_with_the_wrong_secret_is_refused(
    limits: SetLimits, method: str, path: str
) -> None:
    limits(PROXY_SECRET=SECRET)
    async with client_from("10.0.0.1", **{"x-origin-secret": "wrong"}) as client:
        response = await client.request(method, path)
    assert (response.status_code, response.json()) == (403, FORBIDDEN)


async def test_a_request_with_the_secret_is_served(limits: SetLimits) -> None:
    limits(PROXY_SECRET=SECRET)
    async with client_from("10.0.0.1", **FROM_PROXY) as client:
        response = await client.post(f"{API}/urls", json={"url": "https://example.com/a"})
    assert response.status_code == 201


async def test_health_answers_without_the_secret(limits: SetLimits) -> None:
    # The host's own health probe carries no secret.
    limits(PROXY_SECRET=SECRET)
    async with client_from("10.0.0.1") as client:
        response = await client.get(f"{API}/health")
    assert (response.status_code, response.json()) == (200, {"postgres": "ok", "redis": "ok"})


@pytest.mark.parametrize("secret", [None, ""])
async def test_nothing_is_locked_when_no_secret_is_configured(
    limits: SetLimits, secret: str | None
) -> None:
    # Local development and the tests: no secret, no lock. Empty counts as unset.
    limits(PROXY_SECRET=secret)
    async with client_from("10.0.0.1") as client:
        response = await client.post(f"{API}/urls", json={"url": "https://example.com/b"})
    assert response.status_code == 201


async def test_a_refused_request_is_not_counted_by_the_rate_limiter(limits: SetLimits) -> None:
    # One anonymous shorten a minute. Three direct requests are refused first; they must not
    # use up the budget of the address that then comes through the proxy.
    limits(PROXY_SECRET=SECRET, SHORTEN_ANONYMOUS=1)
    async with client_from("10.0.0.1") as direct:
        refused = [await direct.post(f"{API}/urls", json={"url": "https://example.com/c"})]
        refused += [await direct.post(f"{API}/urls", json={"url": "https://example.com/c"})]
        refused += [await direct.post(f"{API}/urls", json={"url": "https://example.com/c"})]
    async with client_from("10.0.0.1", **FROM_PROXY) as proxy:
        served = await proxy.post(f"{API}/urls", json={"url": "https://example.com/d"})
    assert [r.status_code for r in refused] == [403, 403, 403]
    assert served.status_code == 201


async def test_a_refused_request_never_creates_an_account(limits: SetLimits) -> None:
    limits(PROXY_SECRET=SECRET)
    async with client_from("10.0.0.1") as direct:
        response = await direct.post(
            f"{API}/auth/signup", json={"email": "direct@example.com", "password": "correct-horse"}
        )
    assert response.status_code == 403
    # Through the proxy the same login is judged by the route itself: no such Account.
    async with client_from("10.0.0.2", **FROM_PROXY) as proxy:
        login = await proxy.post(
            f"{API}/auth/login",
            data={"username": "direct@example.com", "password": "correct-horse"},
        )
    assert login.status_code == 401


def test_a_new_route_must_be_added_to_the_locked_list_or_exempted() -> None:
    # 11 = 5 auth + 1 health + 5 links. The lock is set on the auth and links routers; a new
    # route fails here until someone decides whether it is locked (add it above) or open.
    api_routes = [
        route
        for included in app.routes
        if isinstance(included, _IncludedRouter)
        for route in included.original_router.routes
        if isinstance(route, APIRoute)
    ]
    assert len(api_routes) == len(LOCKED) + 1
