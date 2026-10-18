# 01: Project skeleton + test harness

**What to build:** A runnable empty backend. One Docker Compose command starts the API, Celery worker, Celery beat, Postgres and Redis. The API has a health endpoint that reports whether Postgres and Redis are reachable. Alembic is set up with an initial (empty) migration. A pytest harness runs tests against the real Postgres and Redis from Compose, gives each test a clean database and a flushed Redis, and supports `time-machine`. This is the prefactor every later ticket builds on. See spec: `.scratch/url-shortener-v1/spec.md`.

**Blocked by:** None (can start immediately)

**Status:** done

- [x] One Compose command brings up api, worker, beat, postgres and redis; all stay running
- [x] `GET /api/v1/health` returns 200 with Postgres and Redis status
- [x] Swagger UI is served at `/docs` (only when `ENVIRONMENT=local`; production hides it)
- [x] Alembic migrations run on startup (or by one documented command)
- [x] Celery worker connects to Redis and can run a trivial task
- [x] pytest runs inside Compose against real Postgres + Redis, with per-test isolation
- [x] Settings (DB URL, Redis URLs, public base URL, token secret, environment) come from environment variables, one settings class per area in `app/core/config.py` (`docs/project-structure.md`); rate limits arrive with ticket 10
- [x] Folder structure, libraries and tooling follow `docs/project-structure.md`
- [x] `backend/` is bind-mounted and the API reloads on file save
- [x] ruff and mypy are configured and pass on the skeleton
- [x] `.gitignore` and `.env.example` exist; `.env` is not committed

## Agent verifies
- `ruff check`, `ruff format --check` and `mypy` pass.
- Run the test suite: a health test (200, both dependencies "ok") passes.
- A test enqueues a trivial Celery task (or calls it eagerly) and gets its result.
- `docker compose ps` shows all five services healthy/running.

## You verify
- Run the Compose up command. Open `http://localhost:<port>/docs` and see Swagger.
- In Swagger, call `GET /api/v1/health` and see 200 with Postgres and Redis "ok".
- Stop Redis (`docker compose stop redis`), call health again, and see it report Redis as down. Start Redis again.
- Run the test command yourself and see it pass.
- Edit the health endpoint's response text, save, and call it again without restarting anything: the change shows up (hot reload works).
- Compare the folder tree with the "Project structure" section in `docs/project-structure.md`.
