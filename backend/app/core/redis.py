# backend/app/core/redis.py
# Async Redis clients: `redis` (main: counters, rate limits) and `cache_redis` (redirect cache).
# They are two separate Redis instances (ADR 0005).
from redis.asyncio import Redis

from app.core.config import settings

redis = Redis.from_url(settings.redis_url, decode_responses=True)
cache_redis = Redis.from_url(settings.cache_redis_url, decode_responses=True)
