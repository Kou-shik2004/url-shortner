# backend/app/tasks/links.py
# delete_link: removes a deleted Short Link from Postgres, the cache Redis and the general Redis.
# Queued by DELETE /api/v1/urls/{short_code}.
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
