# backend/app/main.py
# Creates the FastAPI app, registers the routers and closes connections on shutdown.
import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.db import engine
from app.core.redis import cache_redis, redis
from app.routers import API_PREFIX, auth, health, redirect, urls

# Uvicorn only configures its own loggers; without this, our `app.*` INFO logs would print nothing.
logging.basicConfig(level=logging.INFO, format="%(levelname)s:     %(name)s - %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
    yield  # startup ends here and app starts serving requests
    await engine.dispose()  # runs at shutdown to close the DB connection pool , closes everything
    await redis.aclose()
    await cache_redis.aclose()


def create_app() -> FastAPI:
    app = FastAPI(title="URL Shortener", lifespan=lifespan)
    # All JSON API routes live under /api/v1 so a breaking change can ship as /api/v2.
    app.include_router(auth.router, prefix=API_PREFIX)
    app.include_router(health.router, prefix=API_PREFIX)
    app.include_router(urls.router, prefix=API_PREFIX)
    app.include_router(redirect.router, prefix=API_PREFIX)
    return app


app = create_app()
