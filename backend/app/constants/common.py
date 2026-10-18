# backend/app/constants/common.py
# App-wide constants: the API URL prefix and the environments the app runs in.
from enum import StrEnum

# All JSON API routes live under /api/v1 so a breaking change can ship as /api/v2.
API_PREFIX = "/api/v1"


class Environment(StrEnum):
    LOCAL = "local"
    PRODUCTION = "production"


# Swagger (/docs, /redoc, /openapi.json) is served only here; production hides it.
SHOW_DOCS_IN = {Environment.LOCAL}
