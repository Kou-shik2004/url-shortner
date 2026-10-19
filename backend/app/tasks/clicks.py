# backend/app/tasks/clicks.py
# flush_click_counts: moves pending Click counts from the general Redis into Postgres. Beat runs it
# every FLUSH_INTERVAL (core/celery_app.py, ADR 0001).
from app.core.celery_app import celery_app
from app.core.database import sync_engine
from app.core.redis import sync_redis_client
from app.services import clicks as clicks_service


@celery_app.task
def flush_click_counts() -> None:
    clicks_service.flush_pending(sync_redis_client, sync_engine)
