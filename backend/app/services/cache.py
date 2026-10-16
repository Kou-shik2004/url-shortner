# backend/app/services/cache.py
# Redirect cache (cache-aside) in the cache Redis: look up a Short Code, fall back to Postgres on
# a miss, and keep the result. Every lookup is logged, so the logs show Redis vs Postgres.
import logging
from datetime import datetime, timedelta

from pydantic import BaseModel
from redis.exceptions import RedisError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.redis import cache_redis
from app.models import Link
from app.services import links

logger = logging.getLogger(__name__)

# Stored instead of a link when Postgres has no such Short Code, so bots probing random codes
# do not reach Postgres. Short, because a code created later should not 404 for long.
NOT_FOUND_MARKER = "not-found"
NOT_FOUND_TTL = timedelta(seconds=60)


class CachedLink(BaseModel):
    destination_url: str
    expires_at: datetime | None


def _key(code: str) -> str:
    return f"link:{code}"


def _to_cached(link: Link | None) -> CachedLink | None:
    if link is None:
        return None
    return CachedLink(destination_url=link.destination_url, expires_at=link.expires_at)


async def get_redirect_target(session: AsyncSession, code: str) -> CachedLink | None:
    """Return what the redirect needs for this Short Code, or None if the code is unknown."""
    key = _key(code)
    try:
        cached = await cache_redis.get(key)
    except RedisError as error:
        # The cache is a copy of Postgres, so a down cache slows redirects but does not break them.
        logger.warning("cache Redis unavailable (%s): %s -> Postgres lookup", error, code)
        return _to_cached(await links.get_link(session, code))

    if cached == NOT_FOUND_MARKER:
        logger.info("cache hit (not-found marker): %s", code)
        return None
    if cached is not None:
        logger.info("cache hit: %s", code)
        return CachedLink.model_validate_json(cached)

    logger.info("cache miss: %s -> Postgres lookup", code)
    target = _to_cached(await links.get_link(session, code))
    try:
        if target is None:
            await cache_redis.set(key, NOT_FOUND_MARKER, ex=NOT_FOUND_TTL)
        else:
            # The key ends at the Expiry; links without one (Account links) stay until evicted.
            await cache_redis.set(key, target.model_dump_json(), exat=target.expires_at)
    except RedisError as error:
        logger.warning("cache Redis unavailable (%s): %s not cached", error, code)
    return target
