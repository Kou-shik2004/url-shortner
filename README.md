# Shorty

A URL shortener: turns long URLs into 7-character Short Links. FastAPI + Celery backend, React frontend.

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
- Backend code lives in `backend/app/`, grouped by layer (`core`, `models`, `schemas`, `services`, `routers`, ...) because the project is small.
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

## Deploy

The backend runs on Render (`render.yaml`) and the React app on Vercel (`frontend/vercel.json`). Vercel is the only
public address: it forwards `/api/*` and every Short Link (`/<7 characters>`) to Render, and sends a secret header with
each forwarded request, so the backend can trust the Visitor's IP. Do the steps in this order, because each
needs a value from the one before.

1. **Pick the secret.** A long random value, used in steps 3 and 4: `openssl rand -base64 48`
2. **Vercel, first deploy.** New Project, import this repository, set **Root Directory** to `frontend` (Vite is detected).
   Deploy. Note the address, `https://<project>.vercel.app`. The site shows, but `/api` does not work yet.
3. **Render.** New, Blueprint, pick this repository (it reads `render.yaml`). It asks for two values:
   `LINKS_PUBLIC_BASE_URL` = the Vercel address from step 2 (no trailing slash), `RATELIMIT_PROXY_SECRET` = the secret.
   It makes the API (runs migrations before each deploy), the worker, beat, Postgres and the two Key Value instances.
   When it is live, note the API address, `https://shorty-api-<id>.onrender.com`.
4. **Vercel, connect.** Settings, Environment Variables (Production): `ORIGIN_URL` = the API address from step 3 (no
   trailing slash), `ORIGIN_SECRET` = the secret. Redeploy.
5. **Check it:** `DOCS_HIDDEN=1 ORIGIN_URL=https://shorty-api-<id>.onrender.com scripts/smoke.sh https://<project>.vercel.app`
   (needs `curl` and `python3`; `ORIGIN_URL` also checks Swagger and the rate limit on the Render address itself).
   Then open the Vercel address in a browser, sign up, reload (you stay signed in), and open a Short Link.

- Keep `FORWARDED_ALLOW_IPS` unset on Render. The API trusts `X-Forwarded-For` only on a request that carries the secret;
  a request sent straight to the Render address with a made-up header is not counted by that header (the smoke script checks it).
- Watch on the first deploy: Render's health check calls `/api/v1/health`, which has the default limit of 60 requests a minute per
  IP. If the service is marked unhealthy with 429s in its log, the probe is faster than that.
- Logs of the worker and beat show the click flush (every minute) and the daily cleanup.
- Cost: Render has no free plan for a worker, and a free web service sleeps, so the services use Render's default paid
  plans. Only the cache Key Value instance is free (losing it costs one database lookup per link).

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

## Licence

MIT, see `LICENSE`.
