# backend/app/tasks/links.py
# delete_link: removes a deleted Short Link from Postgres, the cache Redis and the general Redis.
# Queued by DELETE /api/v1/urls/{short_code}.
# delete_expired_links: does the same for every expired Short Link. Beat runs it daily
# (core/celery_app.py).
from redis.exceptions import ConnectionError as RedisConnectionError
from redis.exceptions import TimeoutError as RedisTimeoutError
from sqlalchemy.exc import OperationalError

from app.core.celery_app import celery_app
from app.core.database import sync_engine
from app.core.redis import sync_cache_redis_client, sync_redis_client
from app.services import links as links_service


# Retried with no limit while Postgres or a Redis is unreachable (only connection errors, so a
# bug fails at once): giving up would leave an Account's Short Link cached with no TTL,
# redirecting for ever. Safe because the service is idempotent. Backoff doubles per retry up to
# Celery's default cap of 10 minutes.
@celery_app.task(
    autoretry_for=(OperationalError, RedisConnectionError, RedisTimeoutError),
    retry_backoff=True,
    max_retries=None,
)
def delete_link(code: str) -> None:
    links_service.delete_link(sync_engine, sync_redis_client, sync_cache_redis_client, code)


# No retry: an expired Short Link already answers 410, so a failed run harms nothing and the next
# day's run deletes it. A retry after a Redis failure would find the rows already gone, and what
# is left is harmless: the cache entry's TTL ended at the Expiry, and the next flush takes a
# leftover counter (its UPDATE matches no row). Returns the count, shown in the worker log.
@celery_app.task
def delete_expired_links() -> int:
    return links_service.delete_expired_links(
        sync_engine, sync_redis_client, sync_cache_redis_client
    )
