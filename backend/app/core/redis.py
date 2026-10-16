# backend/app/core/redis.py
# Shared async Redis client for the API.
from redis.asyncio import Redis

from app.core.config import settings

redis = Redis.from_url(settings.redis_url, decode_responses=True)
