# backend/app/main.py
# Creates the FastAPI app, registers the routers and closes connections on shutdown.
import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI, status

from app.constants.common import API_PREFIX, SHOW_DOCS_IN
from app.core.config import settings
from app.core.database import engine
from app.core.redis import cache_redis_client, redis_client
from app.dependencies.origin import require_origin_secret
from app.routers.auth import router as auth_router
from app.routers.health import router as health_router
from app.routers.links import router as links_router
from app.schemas.error import ErrorResponse

# Uvicorn only configures its own loggers; without this, our `app.*` INFO logs would print nothing.
logging.basicConfig(level=logging.INFO, format="%(levelname)s:     %(name)s - %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
    yield  # startup ends here and the app starts serving requests
    # Shutdown: close the DB connection pool and both Redis pools.
    await engine.dispose()
    await redis_client.aclose()
    await cache_redis_client.aclose()


def create_app() -> FastAPI:
    app_kwargs: dict[str, Any] = {"title": "Shorty", "lifespan": lifespan}
    if settings.ENVIRONMENT not in SHOW_DOCS_IN:
        app_kwargs["openapi_url"] = None  # also disables /docs and /redoc
    app = FastAPI(**app_kwargs)
    # Every route is rate limited (dependencies/ratelimit.py), so every route can answer 429.
    rate_limited: dict[int | str, dict[str, Any]] = {
        status.HTTP_429_TOO_MANY_REQUESTS: {
            "model": ErrorResponse,
            "description": "Too many requests; `Retry-After` says in seconds when to try again",
        }
    }
    # With RATELIMIT_PROXY_SECRET set, every route but health needs it (ADR 0004): a request sent
    # straight to the host skips the per-IP limits. Health stays open for the host's own probe.
    # A router's dependencies run before its routes', so a refused request is never counted.
    locked: dict[int | str, dict[str, Any]] = {
        **rate_limited,
        status.HTTP_403_FORBIDDEN: {
            "model": ErrorResponse,
            "description": "The request did not come through the proxy (no or wrong secret)",
        },
    }
    origin_lock = [Depends(require_origin_secret)]
    app.include_router(auth_router, prefix=API_PREFIX, responses=locked, dependencies=origin_lock)
    app.include_router(health_router, prefix=API_PREFIX, responses=rate_limited)
    app.include_router(links_router, prefix=API_PREFIX, responses=locked, dependencies=origin_lock)
    return app


app = create_app()
