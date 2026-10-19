# backend/app/exceptions/auth.py
# Auth errors, raised by the auth service and dependencies and sent as HTTP responses.
from app.constants.auth import ErrorCode
from app.exceptions.base import Conflict, NotAuthenticated, ServiceUnavailable, Unauthorized


class EmailTaken(Conflict):
    DETAIL = ErrorCode.EMAIL_TAKEN


class InvalidCredentials(Unauthorized):
    """Unknown email or wrong password."""

    DETAIL = ErrorCode.INVALID_CREDENTIALS


class InvalidRefreshToken(Unauthorized):
    """The refresh token is missing, malformed, expired, the wrong type, or no longer in Redis."""

    DETAIL = ErrorCode.INVALID_REFRESH_TOKEN


class RefreshUnavailable(ServiceUnavailable):
    """The general Redis is down, so the refresh token cannot be checked. The token itself may be
    fine and works again once Redis is back, so this is 503, not 401."""

    DETAIL = ErrorCode.REFRESH_UNAVAILABLE


class AccessTokenRejected(NotAuthenticated):
    """The Bearer access token is missing, invalid, expired, or its Account no longer exists."""

    DETAIL = ErrorCode.NOT_AUTHENTICATED
