# backend/app/main.py
# Creates the FastAPI app, registers the routers and closes connections on shutdown.
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.db import engine
from app.core.redis import redis
from app.routers import health, redirect, urls

API_PREFIX = "/api/v1"


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
    # Nothing to do at startup. After `yield` (on shutdown) close the DB pool and Redis client.
    yield
    await engine.dispose()
    await redis.aclose()


def create_app() -> FastAPI:
    app = FastAPI(title="URL Shortener", lifespan=lifespan)
    # All JSON API routes live under /api/v1 so a breaking change can ship as /api/v2.
    app.include_router(health.router, prefix=API_PREFIX)
    app.include_router(urls.router, prefix=API_PREFIX)
    app.include_router(redirect.router, prefix=API_PREFIX)
    return app


app = create_app()
