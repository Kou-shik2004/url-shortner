# backend/app/routers/health.py
# GET /api/v1/health: reports whether Postgres and Redis are reachable.
from fastapi import APIRouter, Response, status
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.db import engine
from app.core.redis import redis
from app.schemas.health import DependencyStatus, HealthResponse

router = APIRouter(tags=["health"])


async def _postgres_status() -> DependencyStatus:
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
    except (SQLAlchemyError, OSError):
        return "down"
    return "ok"


async def _redis_status() -> DependencyStatus:
    try:
        await redis.ping()
    except RedisError:
        return "down"
    return "ok"


@router.get(
    "/health",
    responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": HealthResponse}},
)
async def health(response: Response) -> HealthResponse:
    result = HealthResponse(postgres=await _postgres_status(), redis=await _redis_status())
    if "down" in (result.postgres, result.redis):
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return result
