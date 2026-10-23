# backend/app/services/ratelimit.py
# Rate limiting rules: who a request counts as (an Account or an IP), how many requests that
# client may make per minute in each route group, and what happens when it goes over.
import hashlib
import hmac
import ipaddress
import logging
import math
import time
from typing import NamedTuple

import jwt
from fastapi import Request
from limits import RateLimitItemPerMinute
from limits.aio.strategies import SlidingWindowCounterRateLimiter
from limits.errors import StorageError

from app.constants.ratelimit import (
    IP_ONLY_GROUPS,
    IPV6_PREFIX_LENGTH,
    PROXY_SECRET_HEADER,
    Group,
)
from app.core import security
from app.core.config import ratelimit_settings as settings
from app.exceptions.ratelimit import RateLimited

logger = logging.getLogger(__name__)


class Client(NamedTuple):
    key: str
    is_account: bool


def _network_of(host: str) -> str:
    address = ipaddress.ip_address(host)
    # A dual-stack socket shows an IPv4 Visitor as ::ffff:a.b.c.d. Masked to /64 as it is, every
    # IPv4 Visitor would land in the same ::/64 and share one counter.
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped is not None:
        address = address.ipv4_mapped
    if isinstance(address, ipaddress.IPv6Address):
        return str(
            ipaddress.ip_network(f"{address}/{IPV6_PREFIX_LENGTH}", strict=False).network_address
        )
    return str(address)


def _from_trusted_proxy(request: Request) -> bool:
    secret = settings.PROXY_SECRET
    # Empty counts as unset: a blank RATELIMIT_PROXY_SECRET= in an env file would otherwise equal
    # the "" of a request that sends no secret header, and every request would be trusted.
    if not secret:
        return False
    sent = request.headers.get(PROXY_SECRET_HEADER, "")
    # Bytes, because compare_digest raises on a str with non-ASCII characters, and the sender
    # chooses the header value. compare_digest takes the same time wherever the values differ.
    return hmac.compare_digest(sent.encode(), secret.encode())


def client_ip(request: Request) -> str:
    """The Visitor's IP. X-Forwarded-For is a header anyone can send, so it counts only on a
    request that carries the proxy secret (ADR 0004); otherwise it is the address that connected."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded is not None and _from_trusted_proxy(request):
        return _network_of(forwarded.split(",")[0].strip())
    # None only for a socket without an address (ASGI allows it; Uvicorn on TCP never does): such
    # requests share one counter rather than crash.
    return _network_of(request.client.host) if request.client is not None else "unknown"


def identify(request: Request, group: Group, token: str | None) -> Client:
    """An Account when a valid access token is sent, otherwise the IP. The token is only decoded,
    never looked up in Postgres, so a flood of requests costs no database work."""
    if token is not None and group not in IP_ONLY_GROUPS:
        try:
            claims = security.decode_token(token, "access")
        except jwt.InvalidTokenError:
            pass  # not a valid token: the route answers 401 itself, and the sender counts as an IP
        else:
            return Client(f"account:{claims['sub']}", is_account=True)
    return Client(f"ip:{client_ip(request)}", is_account=False)


def email_key(email: str) -> str:
    # Hashed, so a key has a fixed size however long the typed value is, and Redis never holds
    # an email address. Lowercased like the login itself (LoginForm), so "A@x.com" is "a@x.com".
    return hashlib.sha256(email.lower().encode()).hexdigest()


def limit_for(group: Group, client: Client) -> int:
    match group:
        case Group.REDIRECT:
            return settings.REDIRECT
        case Group.SHORTEN:
            return settings.SHORTEN_ACCOUNT if client.is_account else settings.SHORTEN_ANONYMOUS
        case Group.LOGIN:
            return settings.LOGIN
        case Group.LOGIN_EMAIL:
            return settings.LOGIN_EMAIL
        case Group.SIGNUP:
            return settings.SIGNUP
        case Group.DEFAULT:
            return settings.DEFAULT


async def enforce(
    limiter: SlidingWindowCounterRateLimiter, group: Group, key: str, limit: int
) -> None:
    """Count one request for `key` in `group`; raise RateLimited when it is over `limit`."""
    item = RateLimitItemPerMinute(limit)
    try:
        if await limiter.hit(item, group, key):
            return
        stats = await limiter.get_window_stats(item, group, key)
    except StorageError as error:
        # Fail open, like sign-in when the general Redis is down (ticket 15): a limiter outage
        # must not take the whole site down with it.
        logger.warning("general Redis unavailable (%s): %s request not rate limited", error, group)
        return
    # At least 1: a client told to retry in 0 seconds would hit the limit again at once.
    raise RateLimited(max(1, math.ceil(stats.reset_time - time.time())))
