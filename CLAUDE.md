## Agent skills

### Issue tracker

Issues and specs live as local markdown files under `.scratch/<feature>/`. See `docs/agents/issue-tracker.md`.

### Triage labels

Default five-role vocabulary (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`), recorded as a `Status:` line in each issue file. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `CONTEXT.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.

## Project structure

Monorepo: `backend/` (FastAPI + Celery) and `frontend/` (React + Vite) side by side. Domain docs (`CONTEXT.md`, `docs/adr/`) and tickets (`.scratch/`) stay at the root. Backend code is grouped **by layer**.

```
url-shortner/
├── CLAUDE.md  CONTEXT.md  README.md
├── docker-compose.yml        # api, worker, beat, postgres, redis
├── .env.example
├── docs/        adr/, agents/
├── .scratch/    url-shortener-v1/ (spec.md, issues/)
├── backend/
│   ├── Dockerfile  pyproject.toml  uv.lock  alembic.ini
│   ├── alembic/              # migrations
│   ├── app/
│   │   ├── main.py           # app factory, middleware, router registration
│   │   ├── core/             # config (pydantic-settings), db (async + sync engines),
│   │   │                     # redis clients, security (JWT, hashing), ratelimit, celery_app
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

- **Backend:** Python 3.13, uv, FastAPI + uvicorn, pydantic-settings, SQLAlchemy 2.0 + Alembic, asyncpg (API) and psycopg v3 (Celery, sync), redis-py (`redis.asyncio` in the API, sync in Celery), Celery with Redis broker, PyJWT, pwdlib[argon2].
- **Tests:** pytest, pytest-asyncio, httpx async client, time-machine. Real Postgres + Redis from Compose; no mocks of our own infrastructure.
- **Quality gates:** ruff (lint + format) and mypy for the backend; ESLint + `tsc` for the frontend. Run them as part of every ticket's "Agent verifies".
- **Frontend:** TypeScript, React, Vite, react-router, Tailwind CSS. Playwright for browser verification.
- **Dev workflow:** backend runs fully in Docker Compose with `backend/` bind-mounted and `uvicorn --reload`; restart the Celery containers after task changes. Frontend runs natively with `npm run dev`; Vite proxies `/api/*` and Short Code paths to the API container.
- Pick the latest stable version of each library when adding it; `uv.lock` / `package-lock.json` pin them.

## Git conventions

- Commit messages follow **Conventional Commits**: `type(scope): description`, imperative, lowercase, no trailing period. Types: `feat`, `fix`, `docs`, `test`, `refactor`, `chore`, `ci`, `build`. Scope is the area touched (e.g. `links`, `auth`, `redirect`, `clicks`, `ratelimit`, `frontend`, `deploy`).
- One commit per ticket at minimum, made after the ticket's verification passes; reference the ticket in the body (e.g. `Ticket: 02`).
- Track everything needed to build and understand the project (code, docs, ADRs, spec, tickets). Never commit secrets: `.env` is ignored, `.env.example` is tracked.
- Don't push; the user sets up the remote and pushes.
- No AI attribution: never add `Co-Authored-By: Claude` (or any other Claude/AI credit line) to commit messages or PR descriptions.
