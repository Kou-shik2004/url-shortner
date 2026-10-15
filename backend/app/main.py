from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.db import engine
from app.core.redis import redis
from app.routers import health


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    yield
    await engine.dispose()
    await redis.aclose()


def create_app() -> FastAPI:
    app = FastAPI(title="URL Shortener", lifespan=lifespan)
    app.include_router(health.router)
    return app


app = create_app()
