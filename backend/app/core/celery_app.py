# backend/app/core/celery_app.py
# Celery app (broker, task discovery and beat schedule) used by the worker and beat.
from celery import Celery

from app.constants.links import FLUSH_INTERVAL
from app.core.config import settings

celery_app = Celery(
    "url_shortener",
    broker=str(settings.REDIS_URL),
    include=["app.tasks.ping", "app.tasks.clicks", "app.tasks.links"],
)

celery_app.conf.beat_schedule = {
    "flush-click-counts": {
        "task": "app.tasks.clicks.flush_click_counts",
        "schedule": FLUSH_INTERVAL,
    },
}
