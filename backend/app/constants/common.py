# backend/app/constants/common.py
# App-wide constants: the API URL prefix, the environments the app runs in and the Redis timeout.
from enum import StrEnum

# All JSON API routes live under /api/v1 so a breaking change can ship as /api/v2.
API_PREFIX = "/api/v1"

# Seconds a Redis client waits to connect or for one reply. redis-py waits forever by default, so a
# hung Redis would block requests and the fallbacks (Postgres lookup, uncounted Click) never run.
# Redis answers in about 1 ms, so 0.5 s fires only on a real hang and bounds a Visitor's wait.
REDIS_TIMEOUT = 0.5


class Environment(StrEnum):
    LOCAL = "local"
    PRODUCTION = "production"


# Swagger (/docs, /redoc, /openapi.json) is served only here; production hides it.
SHOW_DOCS_IN = {Environment.LOCAL}
