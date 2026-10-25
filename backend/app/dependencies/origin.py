# backend/app/dependencies/origin.py
# The origin lock (ADR 0004): with RATELIMIT_PROXY_SECRET set, a request must carry it, or it did
# not come through Vercel. Registered on the routers in main.py.
from fastapi import Request

from app.core.config import ratelimit_settings
from app.exceptions.ratelimit import OriginForbidden
from app.services import ratelimit as ratelimit_service


async def require_origin_secret(request: Request) -> None:
    # No secret configured (local development, tests): nothing is locked.
    if ratelimit_settings.PROXY_SECRET and not ratelimit_service.from_trusted_proxy(request):
        raise OriginForbidden
