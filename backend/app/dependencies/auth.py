# backend/app/dependencies/auth.py
# Route dependencies: `CurrentAccountDep` (the Account behind the Bearer access token, or 401),
# `OptionalAccountDep` (the same, or None without a token) and `RefreshClaimsDep` (the claims of
# a valid refresh cookie, or 401).
from typing import Annotated, Any

import jwt
from fastapi import Cookie, Depends
from fastapi.security import OAuth2PasswordBearer

from app.constants.common import API_PREFIX
from app.core import security
from app.core.database import SessionDep
from app.exceptions.auth import AccessTokenRejected, InvalidRefreshToken
from app.models.account import Account

# This makes Swagger's "Authorize" button a username + password form that posts to the login
# route, then sends the token as `Authorization: Bearer`. auto_error=False so a missing header
# and a bad token share one 401 below.
_oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{API_PREFIX}/auth/login", auto_error=False)


async def get_optional_account(
    token: Annotated[str | None, Depends(_oauth2_scheme)],
    session: SessionDep,
) -> Account | None:
    """None without a token (anonymous). A token that is sent but rejected is 401, never None,
    so a Creator with an old token is told to refresh instead of being treated as anonymous."""
    if token is None:
        return None
    try:
        claims = security.decode_token(token, "access")
    except jwt.InvalidTokenError:
        raise AccessTokenRejected from None
    account = await session.get(Account, int(claims["sub"]))
    if account is None:
        raise AccessTokenRejected
    return account


async def get_current_account(
    account: Annotated[Account | None, Depends(get_optional_account)],
) -> Account:
    if account is None:
        raise AccessTokenRejected
    return account


async def valid_refresh_claims(
    refresh_token: Annotated[str | None, Cookie()] = None,
) -> dict[str, Any]:
    """Claims of the refresh cookie. Whether its `jti` is still live is checked on use (service)."""
    if refresh_token is None:
        raise InvalidRefreshToken
    try:
        return security.decode_token(refresh_token, "refresh")
    except jwt.InvalidTokenError:
        raise InvalidRefreshToken from None


OptionalAccountDep = Annotated[Account | None, Depends(get_optional_account)]
CurrentAccountDep = Annotated[Account, Depends(get_current_account)]
RefreshClaimsDep = Annotated[dict[str, Any], Depends(valid_refresh_claims)]
