# Shorty

**A URL shortener with cached redirects, buffered Click counts and Accounts. FastAPI, Celery and React.**

![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?logo=react&logoColor=61DAFB)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-DC382D?logo=redis&logoColor=white)
![Celery](https://img.shields.io/badge/Celery-37814A?logo=celery&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

**Live site: [url-shortner-sand-nine.vercel.app](https://url-shortner-sand-nine.vercel.app)**

<!-- DEMO VIDEO: drag the .mp4 into GitHub's editor here and GitHub makes the link. Then delete this comment. -->
<!-- *Caption: say what to watch for, in one sentence.* -->

## Contents

- [Project layout](#project-layout)
- [About](#about)
- [How a Short Link works](#how-a-short-link-works)
- [Try it](#try-it)
- [Requirements](#requirements)
- [Run it with Docker](#run-it-with-docker)
- [Developer setup](#developer-setup)
- [Services and ports](#services-and-ports)
- [Configuration](#configuration)
- [API](#api)
- [Tests and checks](#tests-and-checks)
- [Where it runs](#where-it-runs)
- [License](#license)

## Project layout

```text
url-shortner/
├── backend/                     FastAPI app, Celery tasks, migrations, tests
│   ├── Dockerfile               One image for the api, worker and beat services
│   ├── pyproject.toml           Dependencies, installed with uv (uv.lock pins them)
│   ├── alembic.ini
│   ├── alembic/versions/        Async database migrations, one file per change
│   ├── scripts/start.sh         Production start: migrate, then API + worker + beat
│   ├── tests/                   pytest, against real Postgres and Redis
│   └── app/
│       ├── main.py              Creates the app and registers the routers
│       ├── routers/             HTTP routes: auth, links, health
│       ├── services/            Business logic: links, clicks, cache, short_code, auth, ratelimit
│       ├── models/              SQLAlchemy tables: account, link
│       ├── schemas/             Pydantic request and response shapes
│       ├── dependencies/        Route checks: current Account, owned link, rate limit, origin lock
│       ├── tasks/               Celery jobs: Click flush, delete a link, clean up expired links
│       ├── core/                Settings, database, Redis clients, security, Celery app
│       ├── constants/           Limits, lifetimes, error messages
│       └── exceptions/          HTTP errors the routes raise
├── frontend/                    React app
│   ├── src/
│   │   ├── routes/              Pages: /, /login, /signup, /dashboard
│   │   ├── components/          Page parts, and ui/ for the shadcn components
│   │   ├── auth/                Sign-in state, token in memory, refresh
│   │   ├── lib/                 Small helpers: error messages, copy, formatting
│   │   ├── client/              API client generated from the OpenAPI schema
│   │   └── strings.ts           Every piece of text the page shows
│   ├── e2e/                     Playwright tests, run in a real browser
│   ├── vite.config.ts           Dev server and the proxy to the API
│   └── vercel.json              Routes that send /api/* and Short Links to the API
├── docker-compose.yml           The local stack: frontend, api, worker, beat, postgres, two Redis
├── docker/postgres/             init-test-db.sql, which Compose mounts into Postgres
├── render.yaml                  Render Blueprint: the API container
├── scripts/smoke.sh             Checks a running site through its public address
├── .github/
│   ├── workflows/               Backend CI, frontend CI, keep-alive
│   └── assets/diagrams/         The diagrams in this README and DESIGN.md
├── .env.example                 Settings that work with docker-compose.yml
├── DESIGN.md                    How the system works and why
└── LICENSE
```

Where the Docker files are:

- `backend/Dockerfile` builds the image for `api`, `worker` and `beat`. Compose starts the same image three times with
  different commands (`build: ./backend`), and Render builds it from the same file.
- The `frontend` service has no Dockerfile. Compose runs the official `node:24` image and mounts `frontend/` into it, and
  Vercel builds the frontend itself.
- `docker/postgres/` holds only `init-test-db.sql`. Compose mounts it into the Postgres container, and it creates the test
  database the first time Postgres starts.

## About

Paste a long URL and get a Short Link with a 7-character Short Code. Anyone who opens the Short Link is sent to the
original page. You do not need an Account: a Short Link made without one works for 10 days. An Account's Short Links never
expire, and the Account can see how many times each one was opened and delete it.

- FastAPI serves the API. Celery runs the background jobs: the Click flush every minute and the daily cleanup of expired
  Short Links.
- PostgreSQL is the source of truth. Redis holds the fast data: a cache of Short Links, pending Click counters, rate limit
  counters, refresh token IDs and the Celery queue. There are two Redis instances on purpose, and [DESIGN.md](DESIGN.md)
  explains why.
- React and Vite build the page. Locally, Vite sends `/api` and every Short Link to the API, the same way Vercel does
  online.

This README is for anyone who wants to try Shorty or run it on their own machine. [DESIGN.md](DESIGN.md) explains how it
works and why each choice was made.

## How a Short Link works

1. Shorten. You send a Destination URL. The API makes a Short Code from a hash of the URL and a counter, and stores the
   row in Postgres.
2. Open. A Visitor opens `/<code>`. The API checks the rate limit, then looks in the cache Redis, and falls back to
   Postgres on a miss.
3. Redirect. The API answers `302` with the Destination URL. An expired Short Link answers `410`, an unknown one `404`.
4. Count. Each Click adds one to a counter in Redis. Every 60 seconds the worker adds the counters to Postgres.

## Try it

Open the [live site](https://url-shortner-sand-nine.vercel.app).

- Paste a URL and press the shorten button. You get a Short URL, a Visit button and a Copy button. Without an Account the
  Short Link shows its Expiry.
- Sign up with an email and a password. The dashboard lists your Short Links with their Click Counts, lets you make
  Short Links that never expire, and deletes them after a confirmation.

The first request after a quiet time can take about a minute, because the API container goes to sleep when nobody uses it.

## Requirements

- Docker with the Compose plugin (required). Check with `docker compose version`. Docker Desktop on macOS and Windows
  includes it. On Linux, see [Docker's install guide](https://docs.docker.com/engine/install/).
- Git (required), to clone the repository.
- Node 24 (only for the [developer setup](#developer-setup) and the frontend tests). The Docker setup runs Node inside
  Docker, so it needs nothing on your machine.

## Run it with Docker

Everything runs in Docker: the API, the worker, beat, Postgres, both Redis instances and the page.

```sh
git clone https://github.com/Kou-shik2004/url-shortner.git
cd url-shortner
cp .env.example .env
docker compose up -d --build
```

The first start takes a few minutes: Docker builds the backend image, and the `frontend` container runs `npm ci` before the
page is ready. Follow it with `docker compose logs -f frontend`. The page is ready when Vite prints its address.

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

Both this and the Docker setup above use port 5173, so run only one of them. If the `frontend` container is running, stop it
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

## API

Swagger UI lists every route, but only when `ENVIRONMENT=local`, so the live site hides it. All routes are under `/api/v1`.
Every error body is `{ "detail": ... }`, and every route can also answer 429 when you hit a rate limit.

| Method | Path | Auth | Success | Errors |
|---|---|---|---|---|
| POST | `/urls` with `{ "url": ... }` | optional | 201 with the Short Link. Without a token it is anonymous and expires | 401 (token rejected), 422 |
| GET | `/urls` | required | 200, your Short Links with their Click Counts | 401, 503 |
| GET | `/urls/{short_code}/stats` | required, owner | 200, one Short Link with its Click Count | 401, 404, 503 |
| DELETE | `/urls/{short_code}` | required, owner | 202, deleted in the background | 401, 404 |
| GET | `/urls/{short_code}` | none | 302 to the Destination URL, and counts a Click | 404, 410 expired, 422 |
| POST | `/auth/signup` with `{ "email": ..., "password": ... }` | none | 201, an access token and a refresh cookie | 409 email taken, 422 |
| POST | `/auth/login` as form fields `username` (the email) and `password` | none | 200, an access token and a refresh cookie | 401 |
| POST | `/auth/refresh` | refresh cookie | 200, a new access token and a new cookie | 401, 503 |
| POST | `/auth/logout` | refresh cookie | 204 | none |
| GET | `/auth/me` | required | 200, `email` and `created_at` | 401 |
| GET | `/health` | none | 200, `{ "postgres": "ok", "redis": "ok" }` | 503 |

Make a Short Link without an Account:

```sh
curl -X POST http://localhost:8000/api/v1/urls \
  -H 'content-type: application/json' \
  -d '{"url": "https://example.com/a/very/long/page"}'
```

```json
{
  "short_code": "j1g0ekn",
  "short_url": "http://localhost:8000/api/v1/urls/j1g0ekn",
  "destination_url": "https://example.com/a/very/long/page",
  "created_at": "2026-10-25T20:51:12.971576Z",
  "expires_at": "2026-11-04T20:51:12.971576Z"
}
```

Log in, then make a Short Link that never expires (`expires_at` is `null`):

```sh
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -d 'username=you@example.com&password=your-password' | python3 -c 'import sys, json; print(json.load(sys.stdin)["access_token"])')

curl -X POST http://localhost:8000/api/v1/urls \
  -H "authorization: Bearer $TOKEN" \
  -H 'content-type: application/json' \
  -d '{"url": "https://example.com/mine"}'
```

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

## Where it runs

The live site runs on five services, and a sixth keeps the API awake.

| Service | What runs there | Why there |
|---|---|---|
| Vercel | The React app, and the routes that send `/api/*` and every Short Link to the API | The browser sees one address, so the refresh cookie stays first-party. Vercel adds a secret header, so the API knows a request came through it |
| Render | One container with the API, the Celery worker and Celery beat, started by `backend/scripts/start.sh` | These need processes that stay running. See below |
| Neon | Postgres | The data lives outside the API container, so restarting or replacing the container never touches it |
| Aiven (Valkey) | The general Redis | It saves its data to disk and runs with `noeviction`, because it holds data that exists nowhere else |
| Upstash | The cache Redis | It only holds copies of Short Links. If it is lost, the API reads Postgres |
| GitHub Actions | `keepalive.yml` calls `/api/v1/health` every 10 minutes | The API container sleeps after 15 minutes without a request, and this keeps the first Visitor from waiting about a minute |

### Why not everything on Vercel

Vercel runs code as time-limited functions, not as a process that stays running. Its
[Celery guide](https://vercel.com/docs/frameworks/backend/celery) says tasks run in queue-triggered functions instead of a
persistent worker, and that `celery beat` needs a long-running process, so periodic jobs become Vercel Cron Jobs. Moving
everything there would mean rewriting the Click flush and the cleanup around that model. Render builds the same Dockerfile
as the local stack, so the code does not change. Vercel keeps the page and the routes.

[DESIGN.md](DESIGN.md) explains the decisions behind this layout.

## License

MIT. See [LICENSE](LICENSE).
