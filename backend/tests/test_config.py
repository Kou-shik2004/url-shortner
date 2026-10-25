# backend/tests/test_config.py
# The database URL as hosts hand it out (ticket 13). Neon gives postgresql://...?sslmode=require,
# the libpq spelling. psycopg (Celery tasks) understands it; asyncpg's connect() does not and
# fails with "unexpected keyword argument 'sslmode'" (seen in a run against this stack). asyncpg
# calls the same option `ssl`.
import pytest

from app.core.config import Config

REDIS_URL = "redis://redis:6379/0"


@pytest.mark.parametrize(
    ("url", "async_url", "sync_url"),
    [
        (
            "postgresql://user:secret@db.example.com:5432/app?sslmode=require",
            "postgresql+asyncpg://user:secret@db.example.com:5432/app?ssl=require",
            "postgresql+psycopg://user:secret@db.example.com:5432/app?sslmode=require",
        ),
        # The string exactly as Neon shows it (neon.com/docs/connect/connect-from-any-app).
        # asyncpg's connect() rejects channel_binding as well, so only the async URL drops it.
        (
            "postgresql://alex:AbC123dEf@ep-cool-darkness-a1b2c3d4.us-east-2.aws.neon.tech/dbname"
            "?sslmode=require&channel_binding=require",
            "postgresql+asyncpg://alex:AbC123dEf@ep-cool-darkness-a1b2c3d4.us-east-2.aws.neon.tech"
            "/dbname?ssl=require",
            # SQLAlchemy writes the options in alphabetical order; libpq reads either order.
            "postgresql+psycopg://alex:AbC123dEf@ep-cool-darkness-a1b2c3d4.us-east-2.aws.neon.tech"
            "/dbname?channel_binding=require&sslmode=require",
        ),
        (
            "postgresql://user:secret@db.example.com:5432/app?sslmode=verify-full",
            "postgresql+asyncpg://user:secret@db.example.com:5432/app?ssl=verify-full",
            "postgresql+psycopg://user:secret@db.example.com:5432/app?sslmode=verify-full",
        ),
        # No TLS option (local Compose): nothing is added.
        (
            "postgresql://shortener:shortener@postgres:5432/url_shortener",
            "postgresql+asyncpg://shortener:shortener@postgres:5432/url_shortener",
            "postgresql+psycopg://shortener:shortener@postgres:5432/url_shortener",
        ),
        # Another option is left alone.
        (
            "postgresql://user:secret@db.example.com:5432/app?application_name=shorty",
            "postgresql+asyncpg://user:secret@db.example.com:5432/app?application_name=shorty",
            "postgresql+psycopg://user:secret@db.example.com:5432/app?application_name=shorty",
        ),
    ],
)
def test_database_urls_for_each_driver(url: str, async_url: str, sync_url: str) -> None:
    config = Config(DATABASE_URL=url, REDIS_URL=REDIS_URL)

    assert config.async_database_url == async_url
    assert config.sync_database_url == sync_url
