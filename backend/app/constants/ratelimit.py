# backend/app/constants/ratelimit.py
# Rate limit constants: the route groups that have their own limit, the counter key prefix, the
# proxy secret header and the error message.
from enum import StrEnum


class Group(StrEnum):
    """A set of routes that share one limit. Each group has its own counter, so five login tries
    never use up a shorten budget."""

    REDIRECT = "redirect"
    SHORTEN = "shorten"
    LOGIN = "login"
    LOGIN_EMAIL = "login_email"
    SIGNUP = "signup"
    DEFAULT = "default"


# Groups that are always counted by IP, even when a valid token is sent. Both routes are open to
# anyone, so a token proves nothing: a bot that signs up one Account could otherwise count its
# next sign-ups against that Account and get a fresh budget for every Account it makes.
IP_ONLY_GROUPS = {Group.LOGIN, Group.SIGNUP}

# Start of every counter key in the general Redis.
KEY_PREFIX = "ratelimit"

# Request header that carries ratelimit_settings.PROXY_SECRET (case-insensitive in HTTP).
PROXY_SECRET_HEADER = "x-origin-secret"

# An IPv6 user gets a whole /64 network from the ISP, so one address per request would give a bot
# billions of counters. All addresses in one /64 share one counter.
IPV6_PREFIX_LENGTH = 64


class ErrorCode(StrEnum):
    TOO_MANY_REQUESTS = "Too many requests"
    # A request that did not come through the proxy (dependencies/origin.py).
    FORBIDDEN = "Forbidden"
