# backend/app/core/celery_app.py
# Celery app (broker, task discovery and beat schedule) used by the worker and beat.
import ssl
from urllib.parse import urlsplit

from celery import Celery

from app.constants.links import CLEANUP_SCHEDULE, FLUSH_INTERVAL
from app.core.config import settings


def broker_use_ssl(broker_url: str) -> dict[str, int] | None:
    """TLS options for a rediss:// broker, None for redis://.

    Celery refuses a rediss:// broker unless ssl_cert_reqs is set. CERT_REQUIRED verifies the
    server's certificate; the free general Redis (Aiven Valkey) uses a public CA, so no CA file.
    """
    if urlsplit(broker_url).scheme != "rediss":
        return None
    return {"ssl_cert_reqs": ssl.CERT_REQUIRED}


celery_app = Celery(
    "url_shortener",
    broker=str(settings.REDIS_URL),
    broker_use_ssl=broker_use_ssl(str(settings.REDIS_URL)),
    include=["app.tasks.ping", "app.tasks.clicks", "app.tasks.links"],
)

celery_app.conf.beat_schedule = {
    "flush-click-counts": {
        "task": "app.tasks.clicks.flush_click_counts",
        "schedule": FLUSH_INTERVAL,
    },
    "delete-expired-links": {
        "task": "app.tasks.links.delete_expired_links",
        "schedule": CLEANUP_SCHEDULE,
    },
}
