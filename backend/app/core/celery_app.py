from celery import Celery

from app.core.config import settings

celery_app = Celery("url_shortener", broker=settings.redis_url, include=["app.tasks.ping"])
