# Project structure and stack

Decided requirements for how the code is laid out and which tools it uses. Referenced by the spec and ticket 01. Backend code follows the standard in `.claude/rules/fastapi.md` (adopted 2026-10-19); where this file and the standard disagree, the standard wins and this file is updated.

## Project structure

Monorepo: `backend/` (FastAPI + Celery) and `frontend/` (React + Vite) side by side. Domain docs (`CONTEXT.md`, `docs/adr/`) and tickets (`.scratch/`) stay at the root. Backend code is grouped **by layer** in the `app` package, because the project has one developer and a few small areas (ADR 0006; `fastapi.md`, "Project size decides the structure"). Every other rule of `fastapi.md` applies.

```
url-shortner/
├── CLAUDE.md  CONTEXT.md  README.md
├── docker-compose.yml        # api, worker, beat, postgres, redis (general), redis-cache (ADR 0005)
├── .env.example
├── .github/     workflows/ (backend.yml; frontend.yml added in ticket 11)
├── docker/      postgres/ (init script that creates the test database)
├── docs/        adr/, agents/, project-structure.md
├── .scratch/    url-shortener-v1/ (spec.md, issues/)
├── backend/
│   ├── Dockerfile  pyproject.toml  uv.lock  alembic.ini
│   ├── alembic/              # async migrations, files named YYYY-MM-DD_slug.py
│   ├── app/
│   │   ├── main.py           # app factory, lifespan, router registration, docs hidden in production
│   │   ├── core/             # config (settings classes), database (engine, SessionDep), redis (general + cache
│   │   │                     # clients, RedisDep, CacheRedisDep), security (hashing, JWT), celery_app
│   │   ├── models/           # SQLAlchemy: base (Base + naming convention), account, link
│   │   ├── schemas/          # Pydantic: auth, link, health, error (ErrorResponse)
│   │   ├── services/         # business logic: auth, links, cache, short_code
│   │   ├── dependencies/     # load-check-return route dependencies: auth, links
│   │   ├── exceptions/       # base (HTTP error bases), auth, links
│   │   ├── constants/        # common (API_PREFIX, Environment), auth, links (incl. ErrorCode)
│   │   ├── routers/          # HTTP routes: auth, health, links
│   │   └── tasks/            # Celery tasks: ping, clicks (flush), links (delete, expired cleanup)
│   └── tests/                # pytest integration tests, one file per area
└── frontend/
    ├── package.json  vite.config.ts (dev proxy)  vercel.json (rewrites)
    └── src/
        ├── api/              # fetch client + silent token refresh
        ├── auth/             # auth context, access token in memory
        ├── pages/            # Shorten, Login, Signup, Dashboard
        └── components/
```

Each layer folder holds one file per area, created only when it has content. Routers stay thin; logic lives in `services/`. Ticket 10 added `services/ratelimit.py`, `dependencies/ratelimit.py`, `core/ratelimit.py` (the limiter) and a settings class in `core/config.py`.

- Imports between layers name the module: `from app.services import auth as auth_service`.
- Errors: services and dependencies raise an exception from `exceptions/` (subclass of a base in `exceptions/base.py`, message from the area's `ErrorCode` in `constants/`); routes have no try/except. The body is FastAPI's `{"detail": "..."}`.
- Shared clients (DB session, general Redis, cache Redis) are injected with `Annotated[T, Depends(...)]`, so tests swap them with `app.dependency_overrides`.

## Settings

One `BaseSettings` class per area, all in `app/core/config.py`; each area's variables carry its prefix.

| Class | Prefix | Variables |
|---|---|---|
| `Config` | none | `DATABASE_URL` (plain `postgresql://`; the asyncpg URL is derived), `REDIS_URL`, `ENVIRONMENT` (`local` or `production`, default `production`) |
| `AuthConfig` | `AUTH_` | `AUTH_JWT_SECRET` |
| `LinksConfig` | `LINKS_` | `LINKS_PUBLIC_BASE_URL`, `LINKS_CACHE_REDIS_URL` |
| `RateLimitConfig` | `RATELIMIT_` | `RATELIMIT_REDIRECT`, `_SHORTEN_ANONYMOUS`, `_SHORTEN_ACCOUNT`, `_LOGIN`, `_LOGIN_EMAIL`, `_SIGNUP`, `_DEFAULT` (requests per minute), `RATELIMIT_PROXY_SECRET` (optional) |

Swagger (`/docs`, `/redoc`, `/openapi.json`) is served only when `ENVIRONMENT=local`. Values fixed by the spec (token lifetimes, the 10-day Expiry, Short Code length) are constants, not settings. Rate limits are the `RateLimitConfig` class (`RATELIMIT_` prefix).

## Stack and tooling

- **Backend:** Python 3.13, uv, FastAPI + uvicorn, pydantic-settings, SQLAlchemy 2.0 (async) + Alembic (async template), asyncpg, redis-py (`redis.asyncio`), `limits` (rate limiting, sliding window counter in the general Redis), Celery with Redis broker, PyJWT, pwdlib[argon2], python-multipart (form fields for login). Celery tasks use sync access: psycopg v3 (`psycopg[binary]`, added in ticket 07) and the sync client of the same redis-py package.
- **Database naming:** singular `lower_snake` table names (`account`, `link`), `_at` for datetimes, and the naming convention on `Base.metadata` for every index and constraint. Every migration has a working `downgrade()`.
- **Tests:** pytest, pytest-asyncio, httpx async client, time-machine. Real Postgres + Redis from Compose; no mocks of our own infrastructure; failures are simulated with `app.dependency_overrides`, or, for Celery-side service functions that take their clients as arguments, by passing a failing client directly. There is no mutation tool (decided 2026-10-19); each ticket proves its tests can fail by breaking the code by hand. Rules: `.claude/rules/testing.md`.
- **Quality gates:** ruff (lint + format) and mypy for the backend; ESLint + `tsc` for the frontend. Run them as part of every ticket's "Agent verifies".
- **CI:** GitHub Actions, one workflow per area (`backend.yml`, `frontend.yml`), each filtered by path so it runs only when its files change. Runs on pull requests and pushes to `main`. The backend workflow builds the image and runs the quality gates and pytest through Docker Compose. CI only reports; no branch protection.
- **Frontend:** TypeScript, React, Vite, react-router, Tailwind CSS. Playwright for browser verification.
- **Dev workflow:** backend runs fully in Docker Compose with `backend/` bind-mounted and `uvicorn --reload`; restart the Celery containers after task changes. Frontend runs natively with `npm run dev`; Vite proxies `/api/*` to the API container and rewrites Short Code paths `/{code}` to `/api/v1/urls/{code}`.
- Pick the latest stable version of each library when adding it; `uv.lock` / `package-lock.json` pin them.
