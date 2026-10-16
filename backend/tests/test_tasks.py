# backend/tests/test_tasks.py
# Tests for Celery tasks.
from app.tasks.ping import ping


def test_ping_task_returns_pong() -> None:
    assert ping.apply().get() == "pong"
