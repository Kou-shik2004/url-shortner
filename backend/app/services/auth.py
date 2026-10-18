# backend/app/services/auth.py
# Business logic for Accounts: sign up, check a login, and issue, rotate and revoke refresh tokens.
from dataclasses import dataclass
from typing import Any

import jwt
from fastapi.concurrency import run_in_threadpool
from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants.auth import REFRESH_LIFETIME
from app.core import security
from app.exceptions.auth import EmailTaken, InvalidCredentials, InvalidRefreshToken
from app.models.account import Account


@dataclass
class Tokens:
    access: str
    refresh: str


def _refresh_key(jti: str) -> str:
    return f"refresh:{jti}"


async def signup(session: AsyncSession, email: str, password: str) -> Account:
    # Hashing takes tens of milliseconds of CPU; the threadpool keeps the event loop (and every
    # redirect in flight) from waiting for it.
    password_hash = await run_in_threadpool(security.hash_password, password)
    account = Account(email=email, password_hash=password_hash)
    session.add(account)
    try:
        await session.commit()
    except IntegrityError:
        # The unique index on email is the real check, so two sign-ups racing cannot both win.
        await session.rollback()
        raise EmailTaken from None
    return account


async def login(session: AsyncSession, email: str, password: str) -> Account:
    account = await session.scalar(select(Account).where(Account.email == email))
    if account is None or not await run_in_threadpool(
        security.verify_password, password, account.password_hash
    ):
        raise InvalidCredentials
    return account


async def issue_tokens(redis: Redis, account_id: int) -> Tokens:
    """Create an access and a refresh token; remember the refresh token's `jti` in Redis."""
    refresh_token, jti = security.create_refresh_token(account_id)
    await redis.set(_refresh_key(jti), str(account_id), ex=REFRESH_LIFETIME)
    return Tokens(access=security.create_access_token(account_id), refresh=refresh_token)


async def rotate_refresh_token(redis: Redis, claims: dict[str, Any]) -> Tokens:
    """Spend a valid refresh token's `jti` and issue a new pair (rotation)."""
    # GETDEL reads and deletes in one step, so two requests with the same token cannot both pass.
    account_id = await redis.getdel(_refresh_key(claims["jti"]))
    if account_id is None:
        raise InvalidRefreshToken
    return await issue_tokens(redis, int(account_id))


async def logout(redis: Redis, refresh_token: str) -> None:
    try:
        claims = security.decode_token(refresh_token, "refresh")
    except jwt.InvalidTokenError:
        return  # nothing stored under a token we would not accept anyway
    await redis.delete(_refresh_key(claims["jti"]))
