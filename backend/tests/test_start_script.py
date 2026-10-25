# backend/tests/test_start_script.py
# scripts/start.sh runs the API, the Celery worker and Celery beat in ONE container (ticket 13,
# ADR 0007): the free host has no worker type and no pre-deploy command. Two rules matter:
# migrations run first, and if any process dies the whole container exits, so the host restarts it.
import os
import subprocess
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / "scripts" / "start.sh"
PORT = "10000"
HEALTH = f"http://127.0.0.1:{PORT}/api/v1/health"
# Alembic, Uvicorn and Celery all import the app and connect before they are ready; a loaded
# machine needs a few seconds. Long enough to avoid a false failure, short enough to notice a hang.
STARTUP_SECONDS = 60


@contextmanager
def running_script(env: dict[str, str] | None = None) -> Iterator[subprocess.Popen[bytes]]:
    process = subprocess.Popen(
        ["bash", str(SCRIPT)],
        env={**os.environ, "PORT": PORT, **(env or {})},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,  # own process group, so cleanup reaches the children too
    )
    try:
        yield process
    finally:
        if process.poll() is None:
            os.killpg(process.pid, 15)
            process.wait(timeout=30)
        # The script's children are in its group; make sure none survives into the next test.
        with suppress(ProcessLookupError):
            os.killpg(process.pid, 9)


def wait_for_health() -> None:
    deadline = time.monotonic() + STARTUP_SECONDS
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(HEALTH, timeout=2) as response:
                if response.status == 200:
                    return
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            time.sleep(0.5)
    pytest.fail(f"{HEALTH} did not answer 200 within {STARTUP_SECONDS} s")


def pid_of(*words: str) -> int:
    """The pid of the main process whose command line holds every word (celery ... worker).

    A Celery worker forks children with the same command line; the main one has the lowest pid.
    """
    matches = []
    for entry in Path("/proc").iterdir():
        if entry.name.isdigit():
            try:
                parts = (entry / "cmdline").read_bytes().decode().rstrip("\0").split("\0")
            except OSError:
                continue
            if "celery" in " ".join(parts) and all(word in parts for word in words):
                matches.append(int(entry.name))
    if not matches:
        pytest.fail(f"no process with {words} is running")
    return min(matches)


def test_serves_the_api_with_a_worker_and_beat() -> None:
    with running_script():
        wait_for_health()

        assert pid_of("worker") > 0
        assert pid_of("beat") > 0


def test_exits_with_an_error_when_a_process_dies() -> None:
    with running_script() as process:
        wait_for_health()

        os.kill(pid_of("worker"), 9)

        assert process.wait(timeout=30) == 1


def test_stops_before_serving_when_the_migration_fails() -> None:
    # A database that does not exist: alembic upgrade head fails, so nothing may start.
    missing = os.environ["DATABASE_URL"].rsplit("/", 1)[0] + "/no_such_database"
    with running_script({"DATABASE_URL": missing}) as process:
        assert process.wait(timeout=STARTUP_SECONDS) != 0
        with pytest.raises((urllib.error.URLError, ConnectionError)):
            urllib.request.urlopen(HEALTH, timeout=2)
