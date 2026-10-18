# backend/app/exceptions/auth.py
# Auth errors, raised by the auth service and dependencies and sent as HTTP responses.
from app.constants.auth import ErrorCode
from app.exceptions.base import Conflict, NotAuthenticated, Unauthorized


class EmailTaken(Conflict):
    DETAIL = ErrorCode.EMAIL_TAKEN


class InvalidCredentials(Unauthorized):
    """Unknown email or wrong password."""

    DETAIL = ErrorCode.INVALID_CREDENTIALS


class InvalidRefreshToken(Unauthorized):
    """The refresh token is missing, malformed, expired, the wrong type, or no longer in Redis."""

    DETAIL = ErrorCode.INVALID_REFRESH_TOKEN


class AccessTokenRejected(NotAuthenticated):
    """The Bearer access token is missing, invalid, expired, or its Account no longer exists."""

    DETAIL = ErrorCode.NOT_AUTHENTICATED
