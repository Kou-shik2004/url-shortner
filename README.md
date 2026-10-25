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

Everything below is free and needs no credit card. Free plans change, so check the pages linked in "What the free plans cost
you" before you start (limits last read on 2026-10-25).

How the parts are placed:

| Part | Where | Why there |
|---|---|---|
| React app and the public address | Vercel | Free for personal use. It forwards `/api/*` and every Short Link (`/<7 characters>`) to the API and adds a secret header, so the API can trust the Visitor's IP (ADR 0004). |
| API, Celery worker and Celery beat | One free Render web service | A free Render service has no worker type, so `backend/scripts/start.sh` starts all three in one container (ADR 0007). |
| Postgres | Neon | No expiry and no card. Render's free Postgres is deleted after 30 days. |
| General Redis (refresh tokens, click counters, Celery queue, rate limits) | Aiven for Valkey, free plan | It keeps its data and has backups, and it has no monthly command limit. Render's free Key Value loses everything on a restart. |
| Cache Redis (redirect cache only) | Upstash, free plan | Losing it costs one database lookup per link, and the cache uses about one command per redirect. |

Make these accounts first (GitHub, Vercel, Render, Neon, Aiven, Upstash), then do the steps in this order, because each needs
a value from the one before.

1. **Pick the secret.** A long random value, used in steps 6 and 7: `openssl rand -base64 48`
2. **Neon.** New project. Open **Connect**, turn **Connection pooling** off (the direct address, with no `-pooler` in the
   host), and copy the connection string. Use it as it is: the app converts Neon's `sslmode` and `channel_binding` options for
   its async driver.
3. **Aiven.** Create a **Valkey** service on the **Free** plan. When it runs, copy the **Service URI** (it starts with
   `rediss://`). In the service's advanced settings, set `valkey_maxmemory_policy` to `noeviction`: this Redis holds data that
   exists nowhere else, so it must fail loudly when full and never drop a key (ADR 0005).
4. **Upstash.** Create a Redis database on the free plan and copy its `rediss://` address (the Redis protocol address, not the REST one). Upstash shows it inside a `redis-cli --tls -u redis://...` line: copy only the URL, and write it with `rediss://` (two `s`).
5. **Vercel, first deploy.** New Project, import this repository, set **Root Directory** to `frontend` (Vite is detected).
   Deploy. Note the address, `https://<project>.vercel.app`. The site shows, but `/api` does not work yet.
6. **Render.** New, Blueprint, pick this repository (it reads `render.yaml`). It asks for five values:
   `DATABASE_URL` (step 2), `REDIS_URL` (step 3), `LINKS_CACHE_REDIS_URL` (step 4), `LINKS_PUBLIC_BASE_URL` (the Vercel address
   from step 5, no trailing slash) and `RATELIMIT_PROXY_SECRET` (the secret). When it is live, note the API address,
   `https://shorty-api-<id>.onrender.com`.
7. **Vercel, connect.** Settings, Environment Variables (Production): `ORIGIN_URL` = the API address from step 6 (no
   trailing slash), `ORIGIN_SECRET` = the secret. Redeploy.
8. **Keep-alive.** In your GitHub repository: Settings, Secrets and variables, Actions, Variables, add `SITE_URL` = the Vercel
   address. The workflow `.github/workflows/keepalive.yml` then calls `/api/v1/health` every 10 minutes (see below).
9. **Check it:** `DOCS_HIDDEN=1 ORIGIN_URL=https://shorty-api-<id>.onrender.com scripts/smoke.sh https://<project>.vercel.app`
   (needs `curl` and `python3`; `ORIGIN_URL` also checks Swagger and the rate limit on the Render address itself).
   Then open the Vercel address in a browser, sign up, reload (you stay signed in), and open a Short Link.

- Keep `FORWARDED_ALLOW_IPS` unset on Render. The API trusts `X-Forwarded-For` only on a request that carries the secret.
- **Origin lock:** with `RATELIMIT_PROXY_SECRET` set, the API answers 403 to every request that does not carry the secret,
  except `/api/v1/health` (Render's own probe has no secret). So only Vercel can use the API. This matters because requests sent
  straight to the Render address arrive from many different front-door addresses there, so the per-IP limits never fill up
  (seen live: 70 direct requests were never refused). The smoke script checks the 403.
- Logs: the Render log shows the API, the worker and beat in one stream. The click flush runs every minute, the cleanup
  daily at 00:00 UTC.
- If the service is marked unhealthy with 429s in its log, Render's health probe is faster than the 60 requests a minute that
  `/api/v1/health` allows per IP.

### What the free plans cost you

- **The API sleeps** after 15 minutes without a request ([Render](https://render.com/docs/free)), and the next request waits
  about a minute. The keep-alive workflow prevents that with one request every 10 minutes. GitHub may run it late or skip a
  run, and [turns scheduled workflows off after 60 days without repository activity](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows):
  push a commit or press "Enable workflow" in the Actions tab. Without the keep-alive the site still works, only slowly after idle time.
- **The click flush and the daily cleanup run only while the service is awake.** Clicks wait in Redis and are written to Postgres
  at the next flush (ADR 0001). Render may also restart the service at any time; at worst about a minute of Clicks is lost,
  which ADR 0001 accepts.
- **Aiven saves Redis to disk every 10 minutes.** If it restarts or is switched off, it returns with the last snapshot, so up to 10 minutes of Click counters and refresh tokens can be lost (people would have to sign in again). A free service also gets no choice of region.
- **Aiven switches a free service off when it is not used** ([Aiven](https://aiven.io/free-valkey-database)). The keep-alive
  request reaches Redis through the rate limiter, which counts as use. If the service is off, power it on in the Aiven console.
- **Neon** gives [1 GB of storage and 100 compute-hours a month](https://neon.com/pricing) and sleeps when idle, so the first
  query after a quiet time is a little slower.
- **Upstash** allows [500,000 commands a month](https://upstash.com/pricing/redis). After that the cache stops answering and the
  API reads Postgres for every redirect.
- **Vercel Hobby** is [for personal, non-commercial use only](https://vercel.com/docs/limits/fair-use-guidelines). Do not load test it.
- The free Render instance has 0.1 CPU and 512 MB of memory; the three processes use about 260 MB when idle.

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
