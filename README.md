# Shorty

A URL shortener: turns long URLs into 7-character Short Links. FastAPI + Celery backend, React frontend.
See `.scratch/url-shortener-v1/spec.md` for the spec and `docs/project-structure.md` for the layout.

## Backend (Docker Compose)

```sh
cp .env.example .env
docker compose up -d --build      # api, worker, beat, postgres, redis, redis-cache
# From the host: Postgres is on localhost:5432 (user/password/db: shortener/shortener/url_shortener),
# general Redis is on localhost:6379, cache Redis on localhost:6380. Connect a GUI such as TablePlus or RedisInsight.
```

- Swagger UI: http://localhost:8000/docs (served only when `ENVIRONMENT=local`, as in `.env.example`; production hides it)
- Health: http://localhost:8000/api/v1/health
- Migrations run when the `api` container starts. To run them by hand:
  `docker compose exec api alembic upgrade head`
- Redirect lookups are logged: `docker compose logs -f api` shows `cache hit` or `cache miss -> Postgres lookup`
  for every redirect. The cache Redis (`redis-cache`) is separate from the general Redis (Celery, counters).
- Backend code lives in `backend/app/`, grouped by layer (`core`, `models`, `schemas`, `services`, `routers`, ...) because the project is small (ADR 0006); see `docs/project-structure.md`.
- `backend/` is bind-mounted and the API reloads on save. Restart Celery after task changes:
  `docker compose restart worker beat`

## Frontend (Vite dev server)

Needs the backend running (`docker compose up -d`). Node 24.

```sh
cd frontend
npm install
npm run dev              # http://localhost:5173; proxies /api and /{Short Code} to the API on :8000
npm run generate-client  # after any API change: regenerates src/client from http://localhost:8000/openapi.json
npm run lint && npm run typecheck && npm test && npm run build
npm run test:e2e         # Playwright in a real browser against the running stack (see below)
```

- Component reference with every state of every component (development only): http://localhost:5173/dev/components
- `npm run test:e2e` clears the rate limiter's counters in the general Redis before and after the run
  (`frontend/e2e/reset.ts`, needs `docker compose`), so a run does not leave you rate limited.
  First time on a machine: `npx playwright install chromium`.
- The e2e run makes its own Accounts (emails `e2e-*@example.com`) and removes them, with their links, before and after the run.
- Pages: `/` (shorten + features), `/login`, `/signup`, `/dashboard` (signed in only).
- Design decisions: `DESIGN.md` (tokens, components, do and don't), `PRODUCT.md` (users, purpose).

## Tests and checks

Tests run inside the `api` container against real Postgres and Redis. They use a separate
database (`url_shortener_test`) and Redis db 1 on both Redis instances, so they never touch dev data. The test database is
created only when the Postgres volume is first made; on an older volume run `docker compose down -v` once.

```sh
docker compose exec api pytest
docker compose exec api ruff check .
docker compose exec api ruff format --check .
docker compose exec api mypy .
```

CI (GitHub Actions, `.github/workflows/backend.yml`) runs the same checks and tests on every pull request
and push to `main` that changes backend files. `.github/workflows/frontend.yml` runs ESLint, `tsc -b`, the
Vitest tests and the production build when frontend files change (the Playwright tests need the whole stack, so they run locally).
