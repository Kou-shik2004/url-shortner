# backend/app/exceptions/ratelimit.py
# The errors of the rate limit and the origin lock: a client that went over its limit, and a
# request that did not come through the proxy.
from fastapi import status

from app.constants.ratelimit import ErrorCode
from app.exceptions.base import DetailedHTTPException


class RateLimited(DetailedHTTPException):
    """429 with `Retry-After`: the seconds until the client can try again."""

    STATUS_CODE = status.HTTP_429_TOO_MANY_REQUESTS
    DETAIL = ErrorCode.TOO_MANY_REQUESTS

    def __init__(self, retry_after: int) -> None:
        super().__init__()
        self.headers = {"Retry-After": str(retry_after)}


class OriginForbidden(DetailedHTTPException):
    """403: the request did not carry the proxy secret, so it did not come through Vercel."""

    STATUS_CODE = status.HTTP_403_FORBIDDEN
    DETAIL = ErrorCode.FORBIDDEN
