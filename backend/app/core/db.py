from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import settings

engine = create_async_engine(settings.async_database_url)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)
