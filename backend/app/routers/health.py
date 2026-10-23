# backend/app/routers/health.py
# GET /api/v1/health: reports whether Postgres and Redis are reachable.
from fastapi import APIRouter, Response, status
from redis.asyncio import Redis
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import SessionDep
from app.core.redis import RedisDep
from app.dependencies.ratelimit import DEFAULT_LIMIT
from app.schemas.health import DependencyStatus, HealthResponse

router = APIRouter(tags=["health"])


async def _postgres_status(session: AsyncSession) -> DependencyStatus:
    try:
        await session.execute(text("SELECT 1"))
    except (SQLAlchemyError, OSError):
        return "down"
    return "ok"


async def _redis_status(redis: Redis) -> DependencyStatus:
    try:
        await redis.ping()
    except RedisError:
        return "down"
    return "ok"


@router.get(
    "/health",
    dependencies=[DEFAULT_LIMIT],
    summary="Check Postgres and Redis",
    description="Reports `ok` or `down` for Postgres and the general Redis. "
    "Answers 503 with the same body when either one is down.",
    responses={
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": HealthResponse,
            "description": "Postgres or Redis is down",
        }
    },
)
async def health(response: Response, session: SessionDep, redis: RedisDep) -> HealthResponse:
    result = HealthResponse(
        postgres=await _postgres_status(session), redis=await _redis_status(redis)
    )
    if "down" in (result.postgres, result.redis):
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return result
