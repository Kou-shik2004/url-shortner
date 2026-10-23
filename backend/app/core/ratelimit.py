# backend/app/core/ratelimit.py
# The rate limiter: a sliding window counter (current and previous window, weighted) kept in the
# general Redis by the `limits` library, which runs each check as one atomic Lua script.
# Routes get it injected (dependencies/ratelimit.py) so tests can swap it (fastapi.md, Testing).
from limits.aio.storage import RedisStorage
from limits.aio.strategies import SlidingWindowCounterRateLimiter
from redis.asyncio import Redis

from app.constants.ratelimit import KEY_PREFIX
from app.core.redis import redis_client


def make_rate_limiter(client: Redis) -> SlidingWindowCounterRateLimiter:
    """A limiter that counts in the Redis behind `client`, over its connection pool, so it has the
    same timeouts as every other call to that Redis."""
    storage = RedisStorage(
        "async+redis://",  # the pool decides the address; limits still wants a scheme here
        implementation="redispy",
        # A Redis failure then arrives as one limits.errors.StorageError, not as redis-py errors.
        wrap_exceptions=True,
        key_prefix=KEY_PREFIX,
        # limits documents connection_pool (storage docs) but types its options as scalars only.
        connection_pool=client.connection_pool,  # type: ignore[arg-type]
    )
    return SlidingWindowCounterRateLimiter(storage)


rate_limiter = make_rate_limiter(redis_client)
