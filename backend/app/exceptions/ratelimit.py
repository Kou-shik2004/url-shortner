# backend/app/exceptions/ratelimit.py
# The error for a client that went over its limit.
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
