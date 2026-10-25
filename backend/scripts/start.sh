#!/bin/bash
# Start command for a free host that runs ONE container (ticket 13, ADR 0007): the API, the
# Celery worker and Celery beat together. A free Render web service has no worker type and no
# pre-deploy command, so the migration runs here, first.
# Local development does not use this file: docker-compose.yml runs each part in its own container.
set -eu

alembic upgrade head

uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-10000}" &
# One process: the only tasks are the click flush every minute and the daily cleanup, and the
# free instance has little memory. Beat's schedule file goes to /tmp, as in docker-compose.yml.
celery -A app.core.celery_app worker --loglevel=info --concurrency=1 &
celery -A app.core.celery_app beat --loglevel=info --schedule /tmp/celerybeat-schedule &

# Stop the other two when this script ends, and end on SIGTERM (the host's stop signal).
trap 'kill $(jobs -p) 2>/dev/null || true' EXIT
trap 'exit 143' TERM INT

# Wait for the first of the three to exit. None may exit on its own, so any exit is a failure:
# leave with an error and the host restarts the whole container.
wait -n || true  # a process that died with an error makes wait fail, and set -e would skip the next line
echo "a process exited; stopping the container" >&2
exit 1
