# Project structure and stack

Decided requirements for how the code is laid out and which tools it uses. Referenced by the spec and ticket 01.

## Project structure

Monorepo: `backend/` (FastAPI + Celery) and `frontend/` (React + Vite) side by side. Domain docs (`CONTEXT.md`, `docs/adr/`) and tickets (`.scratch/`) stay at the root. Backend code is grouped **by layer**.

```
url-shortner/
├── CLAUDE.md  CONTEXT.md  README.md
├── docker-compose.yml        # api, worker, beat, postgres, redis (main), redis-cache (ADR 0005)
├── .env.example
├── .github/     workflows/ (backend.yml; frontend.yml added in ticket 11)
├── docker/      postgres/ (init script that creates the test database)
├── docs/        adr/, agents/, project-structure.md
├── .scratch/    url-shortener-v1/ (spec.md, issues/)
├── backend/
│   ├── Dockerfile  pyproject.toml  uv.lock  alembic.ini
│   ├── alembic/              # migrations
│   ├── app/
│   │   ├── main.py           # app factory, middleware, router registration
│   │   ├── core/             # config (pydantic-settings), db (async + sync engines),
│   │   │                     # redis clients, security (JWT, hashing), auth (current-Account dependency), ratelimit, celery_app
│   │   ├── models/           # SQLAlchemy models: account, link
│   │   ├── schemas/          # Pydantic request/response models: auth, link
│   │   ├── services/         # business logic: short_code, links, cache, clicks, auth
│   │   ├── routers/          # HTTP routes: health, links, auth, redirect
│   │   └── tasks/            # Celery tasks: click flush, expired cleanup, delete link
│   └── tests/                # pytest integration tests, one file per area
└── frontend/
    ├── package.json  vite.config.ts (dev proxy)  vercel.json (rewrites)
    └── src/
        ├── api/              # fetch client + silent token refresh
        ├── auth/             # auth context, access token in memory
        ├── pages/            # Shorten, Login, Signup, Dashboard
        └── components/
```

Routers stay thin (HTTP in/out); logic lives in `services/`. Celery tasks call services with the sync DB session.

## Stack and tooling

- **Backend:** Python 3.13, uv, FastAPI + uvicorn, pydantic-settings, SQLAlchemy 2.0 + Alembic, asyncpg (API) and psycopg v3 (Celery, sync), redis-py (`redis.asyncio` in the API, sync in Celery), Celery with Redis broker, PyJWT, pwdlib[argon2], python-multipart (form fields for login).
- **Tests:** pytest, pytest-asyncio, httpx async client, time-machine, mutmut. Real Postgres + Redis from Compose; no mocks of our own infrastructure. mutmut (`docker compose run --rm api mutmut run`) changes the code on purpose and shows which changes no test notices; it is an agent step per ticket, not part of CI. Rules: `.claude/rules/testing.md`.
- **Quality gates:** ruff (lint + format) and mypy for the backend; ESLint + `tsc` for the frontend. Run them as part of every ticket's "Agent verifies".
- **CI:** GitHub Actions, one workflow per area (`backend.yml`, `frontend.yml`), each filtered by path so it runs only when its files change. Runs on pull requests and pushes to `main`. The backend workflow builds the image and runs the quality gates and pytest through Docker Compose. CI only reports; no branch protection.
- **Frontend:** TypeScript, React, Vite, react-router, Tailwind CSS. Playwright for browser verification.
- **Dev workflow:** backend runs fully in Docker Compose with `backend/` bind-mounted and `uvicorn --reload`; restart the Celery containers after task changes. Frontend runs natively with `npm run dev`; Vite proxies `/api/*` to the API container and rewrites Short Code paths `/{code}` to `/api/v1/urls/{code}`.
- Pick the latest stable version of each library when adding it; `uv.lock` / `package-lock.json` pin them.
