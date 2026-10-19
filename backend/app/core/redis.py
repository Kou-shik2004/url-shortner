# backend/app/core/redis.py
# The two Redis clients (ADR 0005) and the dependencies that hand them to routes, plus the sync
# sync clients that Celery tasks use.
# One shared connection pool each per process; routes get them injected so tests can swap them
# (fastapi.md, Testing).
from typing import Annotated, Any

import redis
from fastapi import Depends
from redis.asyncio import Redis

from app.constants.common import REDIS_TIMEOUT
from app.core.config import links_settings, settings

# Shared by every client, async and sync: str replies, and give up on a hung Redis after
# REDIS_TIMEOUT instead of waiting forever.
_CLIENT_OPTIONS: dict[str, Any] = {
    "decode_responses": True,
    "socket_timeout": REDIS_TIMEOUT,
    "socket_connect_timeout": REDIS_TIMEOUT,
}


def make_redis(url: str) -> Redis:
    # Annotated because redis-py leaves from_url untyped.
    client: Redis = Redis.from_url(url, **_CLIENT_OPTIONS)
    return client


# General Redis: Click counters, Celery queue, refresh tokens; rate limits later.
redis_client = make_redis(str(settings.REDIS_URL))
# Cache Redis: redirect cache entries and "not found" markers only.
cache_redis_client = make_redis(str(links_settings.CACHE_REDIS_URL))

# Both Redis again for Celery tasks, which are sync (spec). Connect lazily, like the async ones.
sync_redis_client: redis.Redis = redis.Redis.from_url(str(settings.REDIS_URL), **_CLIENT_OPTIONS)
sync_cache_redis_client: redis.Redis = redis.Redis.from_url(
    str(links_settings.CACHE_REDIS_URL), **_CLIENT_OPTIONS
)


async def get_redis() -> Redis:
    return redis_client


async def get_cache_redis() -> Redis:
    return cache_redis_client


RedisDep = Annotated[Redis, Depends(get_redis)]
CacheRedisDep = Annotated[Redis, Depends(get_cache_redis)]
