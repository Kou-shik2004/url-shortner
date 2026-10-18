# backend/app/core/security.py
# Password hashing (argon2) and JWT creation and checking for access and refresh tokens.
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

import jwt
from pwdlib import PasswordHash

from app.constants.auth import ACCESS_LIFETIME, ALGORITHM, REFRESH_LIFETIME
from app.core.config import auth_settings

TokenType = Literal["access", "refresh"]

# recommended() is argon2id with the library's current safe settings.
_password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return _password_hash.verify(password, password_hash)


def _encode(account_id: int, token_type: TokenType, lifetime: timedelta, **extra: str) -> str:
    now = datetime.now(UTC)
    claims = {
        "sub": str(account_id),
        "type": token_type,
        "iat": now,
        "exp": now + lifetime,
        **extra,
    }
    return jwt.encode(claims, auth_settings.JWT_SECRET, algorithm=ALGORITHM)


def create_access_token(account_id: int) -> str:
    return _encode(account_id, "access", ACCESS_LIFETIME)


def create_refresh_token(account_id: int) -> tuple[str, str]:
    """Return the token and its unique ID (`jti`), which the caller stores in Redis."""
    jti = uuid.uuid4().hex
    return _encode(account_id, "refresh", REFRESH_LIFETIME, jti=jti), jti


def decode_token(token: str, expected_type: TokenType) -> dict[str, Any]:
    """Return the claims of a valid token of the expected type, else raise InvalidTokenError.

    The type check stops a refresh token from working as an access token and the other way round.
    Callers turn InvalidTokenError into their own error (app/exceptions/).
    """
    required = ["exp", "sub", "type"] + (["jti"] if expected_type == "refresh" else [])
    claims: dict[str, Any] = jwt.decode(
        token, auth_settings.JWT_SECRET, algorithms=[ALGORITHM], options={"require": required}
    )
    if claims["type"] != expected_type:
        raise jwt.InvalidTokenError(f"expected a {expected_type} token")
    return claims
