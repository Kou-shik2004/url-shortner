# backend/app/core/celery_app.py
# Celery app (broker, task discovery and beat schedule) used by the worker and beat.
from celery import Celery

from app.core.config import settings

celery_app = Celery("url_shortener", broker=str(settings.REDIS_URL), include=["app.tasks.ping"])
