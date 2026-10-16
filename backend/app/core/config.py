# backend/app/core/config.py
# Settings read from environment variables (database, Redis, base URL, rate limits).
from pydantic_settings import BaseSettings
from sqlalchemy import make_url


class Settings(BaseSettings):
    # Plain postgresql:// URL; the driver-specific URLs below are derived from it.
    database_url: str
    redis_url: str
    # Separate Redis instance for the redirect cache (ADR 0005).
    cache_redis_url: str
    public_base_url: str
    jwt_secret: str

    # Requests per minute per IP or Account (spec: rate limiter table).
    rate_limit_redirect: int = 100
    rate_limit_shorten_anonymous: int = 10
    rate_limit_shorten_account: int = 30
    rate_limit_login: int = 5
    rate_limit_default: int = 60

    @property
    def async_database_url(self) -> str:
        return (
            make_url(self.database_url)
            .set(drivername="postgresql+asyncpg")
            .render_as_string(hide_password=False)
        )

    @property
    def sync_database_url(self) -> str:
        return (
            make_url(self.database_url)
            .set(drivername="postgresql+psycopg")
            .render_as_string(hide_password=False)
        )


settings = Settings()
