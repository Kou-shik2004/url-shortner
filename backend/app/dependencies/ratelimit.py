# backend/app/dependencies/ratelimit.py
# Rate limit dependencies, added to a route with `dependencies=[...]`. They run before the
# route's own dependencies, so a limited request never reaches Postgres or the cache.
# `rate_limit(group)` counts the request for its client (Account or IP) in that route group.
# `LOGIN_EMAIL_LIMIT` also counts login attempts per email typed into the form.
from collections.abc import Awaitable, Callable
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security.utils import get_authorization_scheme_param
from limits.aio.strategies import SlidingWindowCounterRateLimiter

from app.constants.ratelimit import Group
from app.core.ratelimit import rate_limiter
from app.services import ratelimit as ratelimit_service


async def get_rate_limiter() -> SlidingWindowCounterRateLimiter:
    return rate_limiter


RateLimiterDep = Annotated[SlidingWindowCounterRateLimiter, Depends(get_rate_limiter)]


def rate_limit(group: Group) -> Callable[[Request, RateLimiterDep], Awaitable[None]]:
    async def check(request: Request, limiter: RateLimiterDep) -> None:
        # Read by hand, not with OAuth2PasswordBearer: that adds a padlock to the route in Swagger.
        scheme, token = get_authorization_scheme_param(request.headers.get("Authorization"))
        client = ratelimit_service.identify(
            request, group, token if scheme.lower() == "bearer" else None
        )
        await ratelimit_service.enforce(
            limiter, group, client.key, ratelimit_service.limit_for(group, client)
        )

    return check


async def limit_login_email(request: Request, limiter: RateLimiterDep) -> None:
    username = (await request.form()).get("username")
    if isinstance(username, str):  # missing or a file: the route answers 422 itself
        client = ratelimit_service.Client(ratelimit_service.email_key(username), is_account=False)
        await ratelimit_service.enforce(
            limiter,
            Group.LOGIN_EMAIL,
            client.key,
            ratelimit_service.limit_for(Group.LOGIN_EMAIL, client),
        )


DEFAULT_LIMIT = Depends(rate_limit(Group.DEFAULT))
REDIRECT_LIMIT = Depends(rate_limit(Group.REDIRECT))
SHORTEN_LIMIT = Depends(rate_limit(Group.SHORTEN))
SIGNUP_LIMIT = Depends(rate_limit(Group.SIGNUP))
LOGIN_LIMIT = Depends(rate_limit(Group.LOGIN))
LOGIN_EMAIL_LIMIT = Depends(limit_login_email)
