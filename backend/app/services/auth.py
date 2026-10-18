# backend/app/services/auth.py
# Business logic for Accounts: sign up, check a login, and issue, rotate and revoke refresh tokens.
import asyncio
from dataclasses import dataclass

import jwt
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import security
from app.core.redis import redis
from app.models import Account


class EmailTakenError(Exception):
    """An Account with this email already exists."""


class InvalidCredentialsError(Exception):
    """Unknown email or wrong password. Deliberately does not say which."""


class InvalidRefreshTokenError(Exception):
    """The refresh token is malformed, expired, the wrong type, or no longer in Redis."""


@dataclass
class Tokens:
    access: str
    refresh: str


def _refresh_key(jti: str) -> str:
    return f"refresh:{jti}"


async def signup(session: AsyncSession, email: str, password: str) -> Account:
    # Hashing takes tens of milliseconds of CPU; a thread keeps the event loop (and every
    # redirect in flight) from waiting for it.
    password_hash = await asyncio.to_thread(security.hash_password, password)
    account = Account(email=email, password_hash=password_hash)
    session.add(account)
    try:
        await session.commit()
    except IntegrityError:
        # The unique index on email is the real check, so two sign-ups racing cannot both win.
        await session.rollback()
        raise EmailTakenError from None
    return account


async def login(session: AsyncSession, email: str, password: str) -> Account:
    account = await session.scalar(select(Account).where(Account.email == email))
    if account is None or not await asyncio.to_thread(
        security.verify_password, password, account.password_hash
    ):
        raise InvalidCredentialsError
    return account


async def issue_tokens(account_id: int) -> Tokens:
    """Create an access and a refresh token; remember the refresh token's `jti` in Redis."""
    refresh_token, jti = security.create_refresh_token(account_id)
    await redis.set(_refresh_key(jti), str(account_id), ex=security.REFRESH_LIFETIME)
    return Tokens(access=security.create_access_token(account_id), refresh=refresh_token)


async def refresh(refresh_token: str) -> Tokens:
    try:
        claims = security.decode_token(refresh_token, "refresh")
    except jwt.InvalidTokenError:
        raise InvalidRefreshTokenError from None
    # GETDEL reads and deletes in one step, so two requests with the same token cannot both pass.
    account_id = await redis.getdel(_refresh_key(claims["jti"]))
    if account_id is None:
        raise InvalidRefreshTokenError
    return await issue_tokens(int(account_id))


async def logout(refresh_token: str) -> None:
    try:
        claims = security.decode_token(refresh_token, "refresh")
    except jwt.InvalidTokenError:
        return  # nothing stored under a token we would not accept anyway
    await redis.delete(_refresh_key(claims["jti"]))
