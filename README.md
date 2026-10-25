# Shorty

**A URL shortener with fast cached redirects, buffered Click counts and Accounts. FastAPI, Celery and React.**

![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?logo=react&logoColor=61DAFB)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-DC382D?logo=redis&logoColor=white)
![Celery](https://img.shields.io/badge/Celery-37814A?logo=celery&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

**Live site: [url-shortner-sand-nine.vercel.app](https://url-shortner-sand-nine.vercel.app)**

<!-- DEMO VIDEO: drag the .mp4 into GitHub's editor here and GitHub makes the link. Then delete this comment. -->
<!-- *Caption: say what to watch for, in one sentence.* -->

> [!NOTE]
> **Status:** shortening, redirects, Accounts, Click Counts, rate limiting and the free deploy are done and live.
> Load testing has not been done yet.

## About

Paste a long URL and get a Short Link with a 7-character Short Code. Anyone who opens the Short Link is sent to the
original page. You do not need an Account: a Short Link made without one works for 10 days. An Account's Short Links never
expire, and the Account can see how many times each one was opened and delete it.

- **FastAPI** serves the API. **Celery** runs the background jobs: the Click flush every minute and the daily cleanup of
  expired Short Links.
- **PostgreSQL** is the source of truth. **Redis** holds the fast data: a cache of Short Links, pending Click counters,
  rate limit counters, refresh token IDs and the Celery queue. There are two Redis instances on purpose, and
  [DESIGN.md](DESIGN.md) explains why.
- **React and Vite** build the page. Locally, Vite sends `/api` and every Short Link to the API, the same way Vercel does
  online.

This README is about running Shorty. [DESIGN.md](DESIGN.md) explains how it works and why each choice was made.

## Contents

- [How a Short Link works](#how-a-short-link-works)
- [Try it](#try-it)
- [Before you start](#before-you-start)
- [Quick start](#quick-start)
- [Developer setup](#developer-setup)
- [Services and ports](#services-and-ports)
- [Configuration](#configuration)
- [Tests and checks](#tests-and-checks)
- [Deploy for $0](#deploy-for-0)
- [Troubleshooting](#troubleshooting)
- [Project layout](#project-layout)
- [Credits](#credits)
- [License](#license)

## How a Short Link works

1. **Shorten.** You send a Destination URL. The API makes a Short Code from a hash of the URL and a counter, and stores the
   row in Postgres.
2. **Open.** A Visitor opens `/<code>`. The API checks the rate limit, then looks in the cache Redis, and falls back to
   Postgres on a miss.
3. **Redirect.** The API answers `302` with the Destination URL. An expired Short Link answers `410`, an unknown one `404`.
4. **Count.** Each Click adds one to a counter in Redis. Every 60 seconds the worker adds the counters to Postgres.

## Try it

Open the [live site](https://url-shortner-sand-nine.vercel.app).

- Paste a URL and press the shorten button. You get a Short URL, a Visit button and a Copy button. Without an Account the
  Short Link shows its Expiry.
- Sign up with an email and a password. The dashboard lists your Short Links with their Click Counts, lets you make
  Short Links that never expire, and deletes them after a confirmation.

The first request after a quiet time can take about a minute, because the free API host goes to sleep when nobody uses it.

## Before you start

- **Docker with the Compose plugin, required.** Check with `docker compose version`. Docker Desktop on macOS and Windows
  includes it. On Linux, see [Docker's install guide](https://docs.docker.com/engine/install/).
- **Git, required**, to clone the repository.
- **Node 24, only for the [developer setup](#developer-setup) and the frontend tests.** The quick start runs Node inside
  Docker, so it needs nothing on your machine.

## Quick start

Everything runs in Docker: the API, the worker, beat, Postgres, both Redis instances and the page.

```sh
git clone https://github.com/Kou-shik2004/url-shortner.git
cd url-shortner
cp .env.example .env
docker compose up -d --build
```

> [!TIP]
> The first start is slow. Docker builds the backend image, and the `frontend` container runs `npm ci` before the page is
> ready. Follow it with `docker compose logs -f frontend`; the page is ready when Vite prints its address.

Open <http://localhost:5173>.

A Short Link made on your machine points at the API, `http://localhost:8000/api/v1/urls/<code>`, because there is no
Vercel in front of it. The link works when you open that address. To start fresh, run `docker compose down -v`: it removes
the containers and the database.

Other addresses:

- Swagger UI: <http://localhost:8000/docs>. It is shown only when `ENVIRONMENT=local`, as in `.env.example`.
- Health check: <http://localhost:8000/api/v1/health>.

## Developer setup

Run the backend in Docker and the page with npm, so you edit the page with hot reload from your own machine.

```sh
cp .env.example .env
docker compose up -d --build api worker beat    # also starts postgres, redis and redis-cache
cd frontend
npm install
npm run dev                                     # http://localhost:5173
```

Both this and the quick start use port 5173, so start only one of them. If the `frontend` container is running, stop it
with `docker compose stop frontend`.

- `backend/` is mounted into the containers, and the API reloads when you save. Restart Celery after you change a task:
  `docker compose restart worker beat`.
- Migrations run when the `api` container starts. To run them by hand: `docker compose exec api alembic upgrade head`.
- After any API change, run `npm run generate-client` in `frontend/`. It rewrites `src/client` from
  <http://localhost:8000/openapi.json>.
- A page that shows every state of every component, development only: <http://localhost:5173/dev/components>.
- To add a shadcn component: `npx shadcn@latest add <name>`. Components are your own code in `src/components/ui`. Change a
  theme token in `src/index.css` first, and a component variant second.
- Redirects are logged. `docker compose logs -f api` shows `cache hit` or `cache miss -> Postgres lookup` for each one.
- To look inside the data stores from your machine, connect a GUI such as TablePlus or RedisInsight to the ports below.

## Services and ports

![The browser talks to the Vite container, which proxies to the API. The API uses Postgres and both Redis instances. The worker and beat use Postgres and the general Redis.](.github/assets/diagrams/local-stack.png)

| Service | Does | Port on your machine |
|---|---|---|
| `frontend` | Runs the Vite dev server and proxies `/api` and 7-character Short Codes to `api` | 5173 |
| `api` | Runs the migrations, then the FastAPI app with reload | 8000 |
| `worker` | Runs Celery jobs: the Click flush and deleting Short Links | none |
| `beat` | Starts the Click flush every minute and the cleanup every day | none |
| `postgres` | Stores Accounts and Short Links. User, password and database are all `shortener`, `shortener`, `url_shortener` | 5432 (localhost only) |
| `redis` | The general Redis: Click counters, rate limits, refresh token IDs, Celery queue. Never evicts | 6379 (localhost only) |
| `redis-cache` | The cache Redis: copies of Short Links, at most 64 MB, drops the least used | 6380 (localhost only) |

## Configuration

Settings come from environment variables. `cp .env.example .env` gives values that work with Compose.

| Variable | What it does | Local value |
|---|---|---|
| `DATABASE_URL` | Postgres address | `postgresql://shortener:shortener@postgres:5432/url_shortener` |
| `REDIS_URL` | General Redis address | `redis://redis:6379/0` |
| `ENVIRONMENT` | `local` shows Swagger; anything else, or unset, hides it | `local` |
| `AUTH_JWT_SECRET` | Secret that signs the tokens. Use a long random value outside local development | a placeholder |
| `LINKS_PUBLIC_BASE_URL` | The start of every Short Link. The Short Code is added to the end | `http://localhost:8000/api/v1/urls` |
| `LINKS_CACHE_REDIS_URL` | Cache Redis address | `redis://redis-cache:6379/0` |
| `RATELIMIT_*` | Optional. Requests a minute for each route group, for example `RATELIMIT_SIGNUP` | defaults in the code |
| `RATELIMIT_PROXY_SECRET` | The secret Vercel sends in `x-origin-secret`. When set, requests without it get 403 | unset |
| `TEST_DATABASE_URL`, `TEST_REDIS_URL`, `TEST_CACHE_REDIS_URL` | Used only by the backend tests, so they never touch your data | in `.env.example` |

## Tests and checks

The backend tests run inside the `api` container against real Postgres and Redis. They use their own database
(`url_shortener_test`) and Redis database 1 on both instances, so they never touch your data. The test database is created
only when the Postgres volume is first made. On an older volume, run `docker compose down -v` once.

```sh
docker compose exec api pytest
docker compose exec api ruff check .
docker compose exec api ruff format --check .
docker compose exec api mypy .
```

The frontend checks run from `frontend/`:

```sh
npm run lint
npm run typecheck
npm test
npm run build
npm run test:e2e
```

`npm run test:e2e` runs Playwright in a real browser against the running stack. The first time on a machine, run
`npx playwright install chromium`. It clears the rate limit counters in the general Redis before and after the run (it
needs `docker compose`), so a run does not leave you rate limited. It makes its own Accounts (`e2e-*@example.com`) and
removes them with their Short Links before and after.

GitHub Actions runs the backend checks and tests (`backend.yml`) when backend files change, and ESLint, `tsc -b`, the Vitest
tests and the production build (`frontend.yml`) when frontend files change. The Playwright tests need the whole stack, so
they run on your machine.

## Deploy for $0

Everything below is free and needs no credit card. Free plans change, so check the pages linked in
[What the free plans cost you](#what-the-free-plans-cost-you) before you start. Limits were last read on 2026-10-25.

[DESIGN.md](DESIGN.md) explains why the parts are placed this way. In short:

| Part | Where | Why there |
|---|---|---|
| React app and the public address | Vercel | Free for personal use. It forwards `/api/*` and every Short Link (`/<7 characters>`) to the API and adds a secret header, so the API can trust the Visitor's IP |
| API, Celery worker and Celery beat | One free Render web service | A free Render service has no worker type, so `backend/scripts/start.sh` starts all three in one container |
| Postgres | Neon | No expiry and no card. Render's free Postgres is deleted after 30 days |
| General Redis (refresh tokens, click counters, Celery queue, rate limits) | Aiven for Valkey, free plan | It keeps its data, has backups and has no monthly command limit. Render's free Key Value loses everything on a restart |
| Cache Redis (redirect cache only) | Upstash, free plan | Losing it costs one database lookup per link, and the cache uses about one command per redirect |

Make these accounts first: GitHub, Vercel, Render, Neon, Aiven and Upstash. Then do the steps in this order, because each
one needs a value from the one before.

1. **Pick the secret.** A long random value, used in steps 6 and 7: `openssl rand -base64 48`
2. **Neon.** Create a project. Open **Connect**, turn **Connection pooling** off (the direct address, with no `-pooler` in
   the host) and copy the connection string. Use it as it is: the app converts Neon's `sslmode` and `channel_binding`
   options for its async driver.
3. **Aiven.** Create a **Valkey** service on the **Free** plan. When it runs, copy the **Service URI** (it starts with
   `rediss://`). In the service's advanced settings, set `valkey_maxmemory_policy` to `noeviction`. This Redis holds data
   that exists nowhere else, so it must fail loudly when full and never drop a key.
4. **Upstash.** Create a Redis database on the free plan and copy its `rediss://` address (the Redis protocol address, not
   the REST one). Upstash shows it inside a `redis-cli --tls -u redis://...` line. Copy only the URL, and write it with
   `rediss://` (two `s`).
5. **Vercel, first deploy.** New Project, import this repository, and set **Root Directory** to `frontend` (Vite is
   detected). Deploy. Note the address, `https://<project>.vercel.app`. The site shows, but `/api` does not work yet.
6. **Render.** New, Blueprint, pick this repository (it reads `render.yaml`). It asks for five values: `DATABASE_URL`
   (step 2), `REDIS_URL` (step 3), `LINKS_CACHE_REDIS_URL` (step 4), `LINKS_PUBLIC_BASE_URL` (the Vercel address from step
   5, no trailing slash) and `RATELIMIT_PROXY_SECRET` (the secret). When it is live, note the API address,
   `https://<service>.onrender.com`.
7. **Vercel, connect.** Settings, Environment Variables (Production): `ORIGIN_URL` is the API address from step 6 (no
   trailing slash), and `ORIGIN_SECRET` is the secret. Redeploy.
8. **Keep-alive.** In your GitHub repository, go to Settings, Secrets and variables, Actions, Variables, and add `SITE_URL`
   with the Vercel address. The workflow `.github/workflows/keepalive.yml` then calls `/api/v1/health` every 10 minutes.
9. **Check it.** This needs `curl` and `python3`. `ORIGIN_URL` also checks Swagger and the rate limit on the Render address
   itself.

   ```sh
   DOCS_HIDDEN=1 ORIGIN_URL=https://<service>.onrender.com scripts/smoke.sh https://<project>.vercel.app
   ```

   Then open the Vercel address in a browser, sign up, reload (you stay signed in) and open a Short Link.

A few things to know after the deploy:

- Keep `FORWARDED_ALLOW_IPS` unset on Render. The API trusts `X-Forwarded-For` only on a request that carries the secret.
- **Origin lock.** With `RATELIMIT_PROXY_SECRET` set, the API answers 403 to every request that does not carry the secret,
  except `/api/v1/health`, because Render's own probe has no secret. So only Vercel can use the API. This matters because
  requests sent straight to the Render address arrive from many different front-door addresses, so the per-IP limits never
  fill up. The smoke script checks the 403.
- The Render log shows the API, the worker and beat in one stream. The Click flush runs every minute and the cleanup daily
  at 00:00 UTC.
- If Render marks the service unhealthy and its log shows 429 responses, the health probe is faster than the 60 requests a
  minute that `/api/v1/health` allows per IP.

### What the free plans cost you

- The API sleeps after 15 minutes without a request ([Render](https://render.com/docs/free)), and the next request waits
  about a minute. The keep-alive workflow prevents that with one request every 10 minutes. GitHub may run it late or skip a
  run, and
  [turns scheduled workflows off after 60 days without repository activity](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows).
  Push a commit or press "Enable workflow" in the Actions tab. Without the keep-alive the site still works, only slowly
  after idle time.
- The Click flush and the daily cleanup run only while the service is awake. Clicks wait in Redis and are written to
  Postgres at the next flush. Render may also restart the service at any time. At worst about a minute of Clicks is lost.
- Aiven saves Redis to disk every 10 minutes. If it restarts or is switched off, it returns with the last snapshot, so
  up to 10 minutes of Click counters and refresh tokens can be lost (people would have to sign in again). A free service
  also gets no choice of region.
- Aiven switches a free service off when it is not used ([Aiven](https://aiven.io/free-valkey-database)). The
  keep-alive request reaches Redis through the rate limiter, which counts as use. If the service is off, power it on in the
  Aiven console.
- Neon gives [1 GB of storage and 100 compute-hours a month](https://neon.com/pricing) and sleeps when idle, so the
  first query after a quiet time is a little slower.
- Upstash allows [500,000 commands a month](https://upstash.com/pricing/redis). After that the cache stops answering
  and the API reads Postgres for every redirect.
- Vercel Hobby is [for personal, non-commercial use only](https://vercel.com/docs/limits/fair-use-guidelines). Do not
  load test it.
- The free Render instance has 0.1 CPU and 512 MB of memory. The three processes use about 260 MB when idle.

## Troubleshooting

| Symptom | Try |
|---|---|
| `port is already allocated` or Vite says port 5173 is in use | Another Vite is running. Stop it, or stop the `frontend` container if you use the [developer setup](#developer-setup) |
| The page loads but `/api/...` answers 502 | The API is not running. Check `docker compose ps` and `docker compose logs api` |
| The page is blank right after `docker compose up` | The `frontend` container is still running `npm ci`. Watch `docker compose logs -f frontend` |
| A Short Link made locally does not open on port 5173 | Locally it points at the API. Open `http://localhost:8000/api/v1/urls/<code>` |
| Swagger UI answers 404 | `ENVIRONMENT` is not `local`. Production hides Swagger on purpose |
| `Too many requests` (429) | You hit a rate limit. The `Retry-After` header says how many seconds to wait. The anonymous limit is 10 Short Links a minute |
| Backend tests fail with a missing database | The test database is made only when the Postgres volume is first made. Run `docker compose down -v` once |
| A task change has no effect | Celery does not reload. Run `docker compose restart worker beat` |
| The live site is slow on the first request | The free API host was asleep. Wait about a minute |

## Project layout

```text
backend/            FastAPI app (app/), Celery tasks, Alembic migrations, tests, Dockerfile
frontend/           React app (src/), Playwright tests (e2e/), vercel.json
docker/postgres/    Creates the test database the first time Postgres starts
scripts/smoke.sh    Checks a running site through its public address
.github/workflows/  Backend CI, frontend CI and the keep-alive
.github/assets/     The diagrams in this README and in DESIGN.md (.excalidraw sources and .png)
docker-compose.yml  The local stack
render.yaml         The Render Blueprint for the free deploy
DESIGN.md           How the system works and why
```

The backend code is grouped by layer inside `backend/app/`: `routers`, `services`, `models`, `schemas`, `dependencies`,
`constants`, `exceptions`, `tasks` and `core`.

## Credits

Built with [FastAPI](https://fastapi.tiangolo.com/), [SQLAlchemy](https://www.sqlalchemy.org/),
[Alembic](https://alembic.sqlalchemy.org/), [Celery](https://docs.celeryq.dev/), [React](https://react.dev/),
[Vite](https://vite.dev/), [TanStack Router and Query](https://tanstack.com/), [Tailwind CSS](https://tailwindcss.com/),
[shadcn/ui](https://ui.shadcn.com/) and [Phosphor Icons](https://phosphoricons.com/). The diagrams are drawn with
[Excalidraw](https://excalidraw.com/).

## License

MIT. See [LICENSE](LICENSE).
