# backend/app/core/database.py
# Async database engine, session factory and the per-request `SessionDep` dependency, plus the
# sync engine that Celery tasks use.
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings

# pool_pre_ping checks a pooled connection before use, so a Postgres restart does not fail the
# next request with a dead connection.
engine = create_async_engine(settings.async_database_url, pool_pre_ping=True)
SessionFactory = async_sessionmaker(engine, expire_on_commit=False)

# Celery tasks are sync (spec). The engine connects lazily, so the API process never opens it.
sync_engine = create_engine(settings.sync_database_url, pool_pre_ping=True)


async def get_db() -> AsyncIterator[AsyncSession]:
    async with SessionFactory() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_db)]
