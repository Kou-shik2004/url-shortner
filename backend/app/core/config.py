# backend/app/core/config.py
# Settings read from environment variables, one class per area (fastapi.md, Split BaseSettings),
# so no area reads another area's variables: global (no prefix), auth (AUTH_), links (LINKS_),
# rate limits (RATELIMIT_).
from pydantic import PostgresDsn, RedisDsn
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import make_url

from app.constants.common import Environment


class Config(BaseSettings):
    # Plain postgresql:// URL (the form Render gives); the asyncpg URL below is derived from it.
    DATABASE_URL: PostgresDsn
    # General Redis: Click counters, Celery queue, refresh tokens, rate limits (ADR 0005).
    REDIS_URL: RedisDsn
    # Production by default, so a missing variable never exposes Swagger on the live site.
    ENVIRONMENT: Environment = Environment.PRODUCTION

    @property
    def async_database_url(self) -> str:
        return self._database_url_for("postgresql+asyncpg")

    @property
    def sync_database_url(self) -> str:
        """psycopg 3 URL for Celery tasks, which use sync database access (spec)."""
        return self._database_url_for("postgresql+psycopg")

    def _database_url_for(self, drivername: str) -> str:
        url = make_url(str(self.DATABASE_URL)).set(drivername=drivername)
        if drivername == "postgresql+asyncpg":
            # Hosts (Neon) give libpq options. asyncpg's connect() calls `sslmode` by the name
            # `ssl`, and has no channel_binding option at all (it fails on both names).
            query = dict(url.query)
            if "sslmode" in query:
                query["ssl"] = query.pop("sslmode")
            query.pop("channel_binding", None)
            url = url.set(query=query)
        return url.render_as_string(hide_password=False)


class AuthConfig(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="AUTH_")

    # Secret for signing JWTs (env AUTH_JWT_SECRET).
    JWT_SECRET: str


class LinksConfig(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LINKS_")

    # Base of every short_url (the Short Code is appended). Local: the backend redirect route.
    # Production: the Vercel domain (ADR 0004).
    PUBLIC_BASE_URL: str
    # Separate Redis instance for the redirect cache (ADR 0005).
    CACHE_REDIS_URL: RedisDsn


class RateLimitConfig(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="RATELIMIT_")

    # Requests per minute per client (spec). A client is an Account when the request carries a
    # valid access token, otherwise an IP address. Tests lower these.
    #
    # Redirect is high because Visitors are anonymous and many share one IP (mobile carriers,
    # offices): the limit stops one script, it must not ration a crowd. A redirect is a cache hit.
    REDIRECT: int = 1000
    SHORTEN_ANONYMOUS: int = 10
    SHORTEN_ACCOUNT: int = 30
    # Login is counted twice: per IP, and per email typed into the form, so many IPs guessing one
    # Account's password are slowed too. Sign-up is tight so that a bot cannot mint Accounts,
    # each with its own shorten budget.
    LOGIN: int = 5
    LOGIN_EMAIL: int = 10
    SIGNUP: int = 3
    # Every other route: list, stats, delete, refresh, logout, me, health.
    DEFAULT: int = 60
    # Shared secret that Vercel adds to every request it forwards (ticket 13). Only a request that
    # carries it may name the Visitor's IP in X-Forwarded-For (ADR 0004). Unset: the header is
    # never trusted.
    PROXY_SECRET: str | None = None


settings = Config()
auth_settings = AuthConfig()
links_settings = LinksConfig()
ratelimit_settings = RateLimitConfig()
