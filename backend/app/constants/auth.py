# backend/app/constants/auth.py
# Auth constants: token lifetimes, the refresh cookie and the error messages.
from datetime import timedelta
from enum import StrEnum

from app.constants.common import API_PREFIX

ALGORITHM = "HS256"
# Token lifetimes from the spec (ADR 0003).
ACCESS_LIFETIME = timedelta(minutes=15)
REFRESH_LIFETIME = timedelta(days=7)

REFRESH_COOKIE = "refresh_token"
# The browser sends the cookie only to the auth routes, not to every request.
COOKIE_PATH = f"{API_PREFIX}/auth"


class ErrorCode(StrEnum):
    EMAIL_TAKEN = "Email already registered"
    # Deliberately does not say whether the email or the password was wrong.
    INVALID_CREDENTIALS = "Invalid email or password"
    INVALID_REFRESH_TOKEN = "Invalid refresh token"
    NOT_AUTHENTICATED = "Not authenticated"
    REFRESH_UNAVAILABLE = "Refresh is unavailable right now"
