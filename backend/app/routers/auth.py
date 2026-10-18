# backend/app/routers/auth.py
# Auth routes under /api/v1/auth: signup, login, refresh, logout and me.
# The refresh token travels only in an httpOnly cookie; the access token only in the body.
from typing import Annotated

from fastapi import APIRouter, Cookie, Form, HTTPException, Response, status

from app.core.auth import CurrentAccountDep
from app.core.db import SessionDep
from app.core.security import REFRESH_LIFETIME
from app.routers import API_PREFIX
from app.schemas.auth import AccountResponse, Credentials, LoginForm, TokenResponse
from app.services import auth

router = APIRouter(prefix="/auth", tags=["auth"])

REFRESH_COOKIE = "refresh_token"
# The browser sends the cookie only to the auth routes, not to every request.
COOKIE_PATH = f"{API_PREFIX}/auth"
# One set of attributes for set and delete; a delete must match the path to remove the cookie.
_COOKIE_ATTRIBUTES = {"path": COOKIE_PATH, "httponly": True, "secure": True, "samesite": "lax"}


def _set_refresh_cookie_and_reply(response: Response, tokens: auth.Tokens) -> TokenResponse:
    response.set_cookie(
        REFRESH_COOKIE,
        tokens.refresh,
        max_age=int(REFRESH_LIFETIME.total_seconds()),
        **_COOKIE_ATTRIBUTES,  # type: ignore[arg-type]
    )
    return TokenResponse(access_token=tokens.access)


@router.post("/signup", status_code=status.HTTP_201_CREATED)
async def signup(body: Credentials, response: Response, session: SessionDep) -> TokenResponse:
    try:
        account = await auth.signup(session, body.email, body.password)
    except auth.EmailTakenError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered") from None
    return _set_refresh_cookie_and_reply(response, await auth.issue_tokens(account.id))


@router.post("/login")
async def login(
    body: Annotated[LoginForm, Form()], response: Response, session: SessionDep
) -> TokenResponse:
    try:
        account = await auth.login(session, body.username, body.password)
    except auth.InvalidCredentialsError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password") from None
    return _set_refresh_cookie_and_reply(response, await auth.issue_tokens(account.id))


@router.post("/refresh")
async def refresh(
    response: Response, refresh_token: Annotated[str | None, Cookie()] = None
) -> TokenResponse:
    try:
        if refresh_token is None:
            raise auth.InvalidRefreshTokenError
        tokens = await auth.refresh(refresh_token)
    except auth.InvalidRefreshTokenError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid refresh token") from None
    return _set_refresh_cookie_and_reply(response, tokens)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(response: Response, refresh_token: Annotated[str | None, Cookie()] = None) -> None:
    if refresh_token is not None:
        await auth.logout(refresh_token)
    response.delete_cookie(REFRESH_COOKIE, **_COOKIE_ATTRIBUTES)  # type: ignore[arg-type]


@router.get("/me")
async def me(account: CurrentAccountDep) -> AccountResponse:
    return AccountResponse(email=account.email, created_at=account.created_at)
