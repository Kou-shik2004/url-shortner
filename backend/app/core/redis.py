# backend/app/core/redis.py
# The two Redis clients (ADR 0005) and the dependencies that hand them to routes.
# One shared connection pool each per process; routes get them injected so tests can swap them
# (fastapi.md, Testing).
from typing import Annotated

from fastapi import Depends
from redis.asyncio import Redis

from app.core.config import links_settings, settings

# Annotated because redis-py leaves from_url untyped.
# Main Redis: refresh tokens now; Click counters, Celery and rate limits later.
redis_client: Redis = Redis.from_url(str(settings.REDIS_URL), decode_responses=True)
# Cache Redis: redirect cache entries and "not found" markers only.
cache_redis_client: Redis = Redis.from_url(
    str(links_settings.CACHE_REDIS_URL), decode_responses=True
)


async def get_redis() -> Redis:
    return redis_client


async def get_cache_redis() -> Redis:
    return cache_redis_client


RedisDep = Annotated[Redis, Depends(get_redis)]
CacheRedisDep = Annotated[Redis, Depends(get_cache_redis)]
