# backend/app/routers/auth.py
# Auth routes under /api/v1/auth: signup, login, refresh, logout and me.
# The refresh token travels only in an httpOnly cookie; the access token only in the body.
from typing import Annotated

from fastapi import APIRouter, Cookie, Form, Response, status

from app.constants.auth import COOKIE_PATH, REFRESH_COOKIE, REFRESH_LIFETIME
from app.core.database import SessionDep
from app.core.redis import RedisDep
from app.dependencies.auth import CurrentAccountDep, RefreshClaimsDep
from app.dependencies.ratelimit import (
    DEFAULT_LIMIT,
    LOGIN_EMAIL_LIMIT,
    LOGIN_LIMIT,
    SIGNUP_LIMIT,
)
from app.schemas.auth import AccountResponse, Credentials, LoginForm, TokenResponse
from app.schemas.error import ErrorResponse
from app.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["auth"])

# One set of attributes for set and delete; a delete must match the path to remove the cookie.
_COOKIE_ATTRIBUTES = {"path": COOKIE_PATH, "httponly": True, "secure": True, "samesite": "lax"}
_UNAUTHORIZED = {"model": ErrorResponse, "description": "Not signed in or token rejected"}


def _reply_with_tokens(response: Response, tokens: auth_service.Tokens) -> TokenResponse:
    # No refresh token (general Redis down): no cookie, so any cookie the browser holds stays.
    if tokens.refresh is not None:
        response.set_cookie(
            REFRESH_COOKIE,
            tokens.refresh,
            max_age=int(REFRESH_LIFETIME.total_seconds()),
            **_COOKIE_ATTRIBUTES,  # type: ignore[arg-type]
        )
    return TokenResponse(access_token=tokens.access)


@router.post(
    "/signup",
    dependencies=[SIGNUP_LIMIT],
    status_code=status.HTTP_201_CREATED,
    summary="Create an Account",
    description="Creates an Account and signs it in: returns an access token and sets the "
    "refresh cookie. While the general Redis is down, no refresh cookie is set.",
    responses={
        status.HTTP_409_CONFLICT: {"model": ErrorResponse, "description": "Email already taken"}
    },
)
async def signup(
    body: Credentials, response: Response, session: SessionDep, redis: RedisDep
) -> TokenResponse:
    account = await auth_service.signup(session, body.email, body.password)
    return _reply_with_tokens(response, await auth_service.issue_tokens(redis, account.id))


@router.post(
    "/login",
    dependencies=[LOGIN_LIMIT, LOGIN_EMAIL_LIMIT],
    summary="Sign in",
    description="Form fields `username` (the email) and `password`, so Swagger's Authorize box "
    "can sign in. Returns an access token and sets the refresh cookie. While the general Redis "
    "is down, no refresh cookie is set.",
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            "model": ErrorResponse,
            "description": "Wrong email or password",
        }
    },
)
async def login(
    body: Annotated[LoginForm, Form()], response: Response, session: SessionDep, redis: RedisDep
) -> TokenResponse:
    account = await auth_service.login(session, body.username, body.password)
    return _reply_with_tokens(response, await auth_service.issue_tokens(redis, account.id))


@router.post(
    "/refresh",
    dependencies=[DEFAULT_LIMIT],
    summary="Get a new access token",
    description="Uses the refresh cookie once and replaces it (rotation). A refresh token that "
    "was already used or logged out is rejected. If the general Redis fails after the old token "
    "was spent, the reply has an access token but no new cookie.",
    responses={
        status.HTTP_401_UNAUTHORIZED: _UNAUTHORIZED,
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": ErrorResponse,
            "description": "The general Redis is down; the cookie works again once it is back",
        },
    },
)
async def refresh(response: Response, claims: RefreshClaimsDep, redis: RedisDep) -> TokenResponse:
    tokens = await auth_service.rotate_refresh_token(redis, claims)
    return _reply_with_tokens(response, tokens)


@router.post(
    "/logout",
    dependencies=[DEFAULT_LIMIT],
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Sign out",
    description="Invalidates the refresh token on the server and clears the cookie. Always 204; "
    "while the general Redis is down, only the cookie is cleared and the server copy expires "
    "on its own.",
)
async def logout(
    response: Response, redis: RedisDep, refresh_token: Annotated[str | None, Cookie()] = None
) -> None:
    if refresh_token is not None:
        await auth_service.logout(redis, refresh_token)
    response.delete_cookie(REFRESH_COOKIE, **_COOKIE_ATTRIBUTES)  # type: ignore[arg-type]


@router.get(
    "/me",
    dependencies=[DEFAULT_LIMIT],
    summary="The signed-in Account",
    description="Needs a Bearer access token.",
    responses={status.HTTP_401_UNAUTHORIZED: _UNAUTHORIZED},
)
async def me(account: CurrentAccountDep) -> AccountResponse:
    return AccountResponse(email=account.email, created_at=account.created_at)
