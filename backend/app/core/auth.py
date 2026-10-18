# backend/app/core/auth.py
# `CurrentAccountDep`: the Account behind the Bearer access token, or a 401.
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from app.core import security
from app.core.db import SessionDep
from app.models import Account
from app.routers import API_PREFIX

# This makes Swagger's "Authorize" button a username + password form that posts to the login
# route, then sends the token as `Authorization: Bearer`. auto_error=False so a missing header
# and a bad token share one 401 below.
_oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{API_PREFIX}/auth/login", auto_error=False)


async def get_current_account(
    token: Annotated[str | None, Depends(_oauth2_scheme)],
    session: SessionDep,
) -> Account:
    unauthorized = HTTPException(
        status.HTTP_401_UNAUTHORIZED, "Not authenticated", headers={"WWW-Authenticate": "Bearer"}
    )
    if token is None:
        raise unauthorized
    try:
        claims = security.decode_token(token, "access")
    except jwt.InvalidTokenError:
        raise unauthorized from None
    account = await session.get(Account, int(claims["sub"]))
    if account is None:
        raise unauthorized
    return account


CurrentAccountDep = Annotated[Account, Depends(get_current_account)]
