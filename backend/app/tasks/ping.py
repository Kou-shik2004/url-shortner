# backend/app/tasks/ping.py
# Trivial Celery task used to prove the worker is connected and running.
from app.core.celery_app import celery_app


@celery_app.task
def ping() -> str:
    return "pong"
