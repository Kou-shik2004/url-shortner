---
paths:
  - "backend/**/*.py"
---

# FastAPI production standards

Production standards from zhanymkanov/fastapi-best-practices, with the guide's outdated syntax
fixed. This is the standard for all backend code. It is a reference, not a checklist for every
change: when the code I write touches an area below, I write it the way the standard says.

- Project docs follow this standard. When `docs/project-structure.md`, the spec, a ticket or an
  ADR disagrees with it, update the doc in the same change.
- This file says **how** code is written. `engineering.md` says **whether** it should exist: no
  empty `utils.py`, no custom base model before a model needs it.
- Facts below were checked against the installed versions (FastAPI 0.143); recheck a claim
  against the library source or docs before relying on it.
- The folder layout depends on project size (next sections). This project (one developer, a
  small app) uses the **by-layer** layout in `backend/app/` (ADR 0006); everything else applies
  as written. Examples below use the by-domain paths (`src/auth/config.py`); in a by-layer
  project the same code lives in the matching layer folder.

## Versions

| Dependency        | Minimum | Notes                                                    |
|-------------------|---------|----------------------------------------------------------|
| Python            | 3.11    | `StrEnum`, `X \| Y` unions                                |
| FastAPI           | 0.115   | `Annotated[T, Depends(...)]` is the idiomatic form       |
| Pydantic          | 2.7     | v1 APIs (`.dict()`, `json_encoders`) are deprecated      |
| pydantic-settings | 2.4     | Separate package since Pydantic v2                       |
| SQLAlchemy        | 2.0     | Async API (`AsyncSession`, `async_sessionmaker`)         |
| Alembic           | 1.13    | Async-aware migrations                                   |
| httpx             | 0.27    | `ASGITransport` for in-process tests                     |
| PyJWT             | 2.9     | Not `python-jose` (unmaintained)                         |
| ruff              | 0.6     | Replaces black, isort, autoflake                         |

## Project size decides the structure

Before choosing a layout, answer two questions: how many developers work on the project, and how
big is it (how many separate areas such as auth, links, billing)? The source guide chose its
by-domain layout for "our monolith with many domains and modules" and says organising by file type
"works well for microservices or smaller projects".

| Project | Layout |
|---|---|
| One or two developers, a handful of areas | **By layer**: one folder per file type, one file per area inside |
| Several developers, or many areas | **By domain**: one package per bounded context |

Switch from by layer to by domain when the team grows past two developers, the areas pass five
or six, or changing one feature routinely means editing four or five layer folders.

**Only the folder layout depends on size.** Every other section of this file (async, Pydantic,
settings split, dependencies, errors, responses, JWT, database, migrations, background work, API
docs, testing, linting) applies at every size, with the same file names per area.

### By layer (small projects)

```
app/
├── main.py           # FastAPI app + lifespan
├── core/             # config.py (one BaseSettings class per area), database.py, redis.py, security.py
├── models/           # SQLAlchemy: base.py (Base + naming convention), one file per table
├── schemas/          # Pydantic: one file per area, error.py
├── services/         # business logic, one file per area
├── dependencies/     # route dependencies, one file per area
├── exceptions/       # base.py (HTTP error bases), one file per area
├── constants/        # common.py, one file per area (constants and ErrorCode)
├── routers/          # endpoints, one file per area
└── tasks/            # Celery tasks
```

Imports name the module: `from app.services import auth as auth_service`,
`from app.constants.links import ErrorCode`.

## Project structure (by domain, large projects)

Organize by domain, not by file type. One package per bounded context.

```
src/
├── {domain}/           # e.g. auth/, posts/
│   ├── router.py       # endpoints
│   ├── schemas.py      # Pydantic models
│   ├── models.py       # SQLAlchemy models
│   ├── service.py      # business logic
│   ├── dependencies.py # route dependencies
│   ├── config.py       # domain BaseSettings
│   ├── constants.py    # constants and error codes
│   ├── exceptions.py   # domain exceptions
│   └── utils.py
├── config.py           # global BaseSettings
├── models.py           # shared Pydantic / ORM bases
├── exceptions.py       # global exceptions
├── database.py         # async engine + session factory
└── main.py             # FastAPI app + lifespan
```

Cross-domain imports use the explicit module name, never `import *` or deep paths:

```python
from src.auth import constants as auth_constants
from src.notifications import service as notification_service
from src.posts.constants import ErrorCode as PostsErrorCode
```

## Async routes

| Route does this                       | Use                                              |
|---------------------------------------|--------------------------------------------------|
| Awaitable non-blocking I/O            | `async def`                                      |
| Blocking I/O, no async client exists  | `def` (FastAPI runs it in a threadpool)          |
| Mix of both                           | `async def` + `run_in_threadpool` for the blocking part |
| CPU-bound work (over ~50 ms)          | Worker process (Celery / Arq / RQ)               |

```python
# DON'T: blocks the whole event loop
@router.get("/bad")
async def bad():
    time.sleep(10)
    return {"ok": True}

# DO: sync route, runs in the threadpool
@router.get("/sync-ok")
def sync_ok():
    time.sleep(10)
    return {"ok": True}

# DO: awaitable call
@router.get("/async-ok")
async def async_ok():
    await asyncio.sleep(10)
    return {"ok": True}

# DO: async route calling a sync library
from fastapi.concurrency import run_in_threadpool

@router.get("/wrap")
async def wrap():
    return await run_in_threadpool(legacy_sync_client.fetch, "id")
```

- The default threadpool has 40 threads. Saturating it slows every sync route.
- Threads cost more than coroutines. Don't make routes sync "just because".
- Inside `async def`, never call `requests`, `time.sleep`, blocking `open()` or a sync DB / Redis
  client. Use `httpx.AsyncClient`, `asyncio.sleep`, `aiofiles`, async drivers.

## Pydantic

### Use built-in validators

```python
from enum import StrEnum
from pydantic import AnyUrl, BaseModel, EmailStr, Field


class MusicBand(StrEnum):
    AEROSMITH = "AEROSMITH"
    QUEEN = "QUEEN"
    ACDC = "AC/DC"


class UserCreate(BaseModel):
    first_name: str = Field(min_length=1, max_length=128)
    username: str = Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")
    email: EmailStr
    age: int = Field(ge=18)
    favorite_band: MusicBand | None = None
    website: AnyUrl | None = None
```

- Never `Field(ge=18, default=None)`: the constraint and the default contradict. Either required
  (`Field(ge=18)`) or optional (`int | None = Field(default=None, ge=18)`).
- v2 only: `model_dump()`, `model_dump(mode="json")`, `model_validate()`, `model_config`,
  `@field_validator`, `@field_serializer`. Never `.dict()`, `.json()`, `.parse_obj()`,
  `class Config`, `json_encoders`, `@validator`, `regex=`.

### Custom base model

```python
from datetime import datetime
from zoneinfo import ZoneInfo
from pydantic import BaseModel, ConfigDict, field_serializer


class CustomModel(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    @field_serializer("*", when_used="json", check_fields=False)
    def _serialize_datetimes(self, value):
        if isinstance(value, datetime):
            if value.tzinfo is None:
                value = value.replace(tzinfo=ZoneInfo("UTC"))
            return value.strftime("%Y-%m-%dT%H:%M:%S%z")
        return value

    def serializable_dict(self) -> dict:
        return self.model_dump(mode="json")
```

### Split BaseSettings by domain

One class per area, each with its own env prefix. By domain: one `config.py` per package. By
layer: all classes in `core/config.py`.

```python
# src/auth/config.py
from datetime import timedelta
from pydantic_settings import BaseSettings, SettingsConfigDict


class AuthConfig(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="AUTH_", env_file=".env", extra="ignore")

    JWT_ALG: str
    JWT_SECRET: str
    JWT_EXP_MINUTES: int = 5
    REFRESH_TOKEN_KEY: str
    REFRESH_TOKEN_EXP: timedelta = timedelta(days=30)
    SECURE_COOKIES: bool = True


auth_settings = AuthConfig()
```

```python
# src/config.py
from pydantic import PostgresDsn, RedisDsn
from pydantic_settings import BaseSettings

from src.constants import Environment


class Config(BaseSettings):
    DATABASE_URL: PostgresDsn
    REDIS_URL: RedisDsn
    SITE_DOMAIN: str = "myapp.com"
    ENVIRONMENT: Environment = Environment.PRODUCTION
    SENTRY_DSN: str | None = None
    CORS_ORIGINS: list[str]
    CORS_ORIGINS_REGEX: str | None = None
    CORS_HEADERS: list[str]
    APP_VERSION: str = "1.0"


settings = Config()
```

## Dependencies

### Annotated form only

```python
from typing import Annotated
from fastapi import Depends

PostDep = Annotated[dict, Depends(valid_post_id)]

@router.get("/posts/{post_id}")
async def get_post(post: PostDep):
    return post

# Never the default-argument form:
# async def get_post(post: dict = Depends(valid_post_id)): ...
```

### Validate inside dependencies

```python
async def valid_post_id(post_id: UUID4) -> dict:
    post = await service.get_by_id(post_id)
    if not post:
        raise PostNotFound()
    return post
```

### Chain dependencies

```python
async def valid_owned_post(
    post: Annotated[dict, Depends(valid_post_id)],
    token_data: Annotated[dict, Depends(parse_jwt_data)],
) -> dict:
    if post["creator_id"] != token_data["user_id"]:
        raise UserNotOwner()
    return post


async def valid_active_creator(
    token_data: Annotated[dict, Depends(parse_jwt_data)],
) -> dict:
    user = await users_service.get_by_id(token_data["user_id"])
    if not user["is_active"]:
        raise UserIsBanned()
    if not user["is_creator"]:
        raise UserNotCreator()
    return user
```

- Dependencies are cached per request: the same `Depends(x)` used five times runs once.
- Prefer `async def` dependencies. Sync dependencies run in the threadpool, wasted overhead for
  small checks.
- Use the same path variable name across endpoints to share a dependency (`profile_id` in both
  `/profiles/{profile_id}` and `/creators/{profile_id}`).

## Errors

- Catch the specific exception class, then raise `HTTPException` with a meaningful status. Never
  wrap a route body in `try/except Exception`; it hides bugs.
- Domain exceptions live in `exceptions.py` with error codes in `constants.py`.

## Responses

- Declare the response with the return type annotation (`-> LinkResponse`). Use
  `response_model=` only when the function returns something else (a dict, an ORM row) that the
  model should filter.
- Returning a model you built is fine. The guide's "constructed twice" warning is outdated:
  FastAPI 0.143 validates the returned instance directly (`fastapi/routing.py`,
  `serialize_response`), and Pydantic v2 does not rebuild an instance of the same class.

## Authentication (JWT)

```python
import jwt  # PyJWT
from jwt.exceptions import InvalidTokenError

def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALG])
    except InvalidTokenError as exc:
        raise InvalidCredentials() from exc
```

## Database (SQLAlchemy 2.0 async)

```python
# src/database.py
from collections.abc import AsyncIterator
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

engine = create_async_engine(str(settings.DATABASE_URL), pool_pre_ping=True)
SessionFactory = async_sessionmaker(engine, expire_on_commit=False)


async def get_db() -> AsyncIterator[AsyncSession]:
    async with SessionFactory() as session:
        yield session
```

- Don't pick `encode/databases` (maintenance mode). Never use a sync session inside `async def`.

### Naming conventions

- `lower_case_snake`
- Singular table names: `post`, `user`, `post_like`
- Group related tables with a prefix: `payment_account`, `payment_bill`
- `_at` suffix for `datetime`, `_date` suffix for `date`
- Same FK column name everywhere (`profile_id`, not `user_id` in one table and `profile_id` in
  another)

### Index and constraint naming

```python
from sqlalchemy import MetaData

POSTGRES_INDEXES_NAMING_CONVENTION = {
    "ix": "%(column_0_label)s_idx",
    "uq": "%(table_name)s_%(column_0_name)s_key",
    "ck": "%(table_name)s_%(constraint_name)s_check",
    "fk": "%(table_name)s_%(column_0_name)s_fkey",
    "pk": "%(table_name)s_pkey",
}
metadata = MetaData(naming_convention=POSTGRES_INDEXES_NAMING_CONVENTION)
```

### SQL first, Pydantic second

- Do joins, aggregation and JSON shaping in SQL; Postgres is faster than CPython at it.
- Aggregate nested objects into JSON in the DB for nested responses.
- Pydantic validates the result for the response; it does not transform it.

```python
from sqlalchemy import func, select

async def get_posts(session: AsyncSession, creator_id: UUID4, *, limit: int = 10, offset: int = 0):
    stmt = (
        select(
            Post.id,
            Post.slug,
            Post.title,
            func.json_build_object(
                "id", Profile.id,
                "first_name", Profile.first_name,
                "username", Profile.username,
            ).label("creator"),
        )
        .join(Profile, Post.owner_id == Profile.id)
        .where(Post.owner_id == creator_id)
        .limit(limit)
        .offset(offset)
    )
    return (await session.execute(stmt)).mappings().all()
```

## Migrations (Alembic)

- Migrations are static and reversible: every `upgrade()` has a working `downgrade()`.
- Async template: `alembic init -t async migrations`.
- Descriptive file names:

  ```ini
  # alembic.ini
  file_template = %%(year)d-%%(month).2d-%%(day).2d_%%(slug)s
  ```

## Background work

| Use BackgroundTasks when             | Use Celery / Arq / RQ when                   |
|--------------------------------------|----------------------------------------------|
| Task takes under a second            | Task takes seconds to minutes                |
| Failure can be silently dropped      | You need retries, dead letter or visibility  |
| In-process (send email, log a row)   | CPU-heavy or needs a separate pool           |
| No scheduling needed                 | You need cron, ETA or rate limiting          |

```python
from fastapi import BackgroundTasks

@router.post("/signup")
async def signup(data: SignupIn, bg: BackgroundTasks):
    user = await service.create_user(data)
    bg.add_task(send_welcome_email, user.email)
    return user
```

BackgroundTasks run after the response, in the same worker process. If the worker dies the task
is lost and never retried. Don't use them for anything you'd page on.

## API documentation

### Hide docs outside selected environments

```python
from fastapi import FastAPI

SHOW_DOCS_IN = {"local", "staging"}
app_kwargs = {"title": "My API"}
if settings.ENVIRONMENT not in SHOW_DOCS_IN:
    app_kwargs["openapi_url"] = None  # disables /docs and /redoc

app = FastAPI(**app_kwargs)
```

### Document endpoints fully

```python
from fastapi import APIRouter, status

router = APIRouter()


@router.post(
    "/items",
    status_code=status.HTTP_201_CREATED,
    summary="Create an item",
    description="Creates an item owned by the authenticated user.",
    tags=["items"],
    responses={
        status.HTTP_400_BAD_REQUEST: {"model": ErrorResponse, "description": "Validation error"},
        status.HTTP_409_CONFLICT: {"model": ErrorResponse, "description": "Slug already exists"},
    },
)
async def create_item(payload: ItemCreate) -> ItemResponse: ...
```

## Testing

```python
import pytest
from httpx import ASGITransport, AsyncClient

from src.main import app


@pytest.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac


async def test_create_post(client: AsyncClient):
    resp = await client.post("/posts", json={"title": "hi"})
    assert resp.status_code == 201
```

- Set up the async test client from day one. Don't use `async_asgi_testclient` (unmaintained).
- With `asyncio_mode = "auto"` no `@pytest.mark.asyncio` marker is needed.
- Swap dependencies with `app.dependency_overrides`, not monkeypatching internals:

```python
def fake_user():
    return {"user_id": "00000000-0000-0000-0000-000000000001"}


@pytest.fixture
def override_auth():
    app.dependency_overrides[parse_jwt_data] = fake_user
    yield
    app.dependency_overrides.clear()
```

- Don't mock the database in integration tests; use a real DB.
- To simulate a failure that can't be produced otherwise (an unreachable Redis, a refused
  write), override the dependency with a client that fails. This is why shared clients (DB
  session, Redis) are injected with `Annotated[T, Depends(...)]` and not imported as globals.

## Linting

```shell
ruff check --fix src
ruff format src
```

Run in a pre-commit hook or CI.

## Anti-patterns

| Anti-pattern | Why it's wrong | Fix |
|---|---|---|
| `requests.get(...)` inside `async def` | Blocks the event loop | `httpx.AsyncClient` or `await run_in_threadpool(requests.get, ...)` |
| `time.sleep` / blocking `open()` / sync DB driver inside `async def` | Blocks the loop | `asyncio.sleep`, `aiofiles`, async driver |
| `from jose import jwt` | Unmaintained | `import jwt` (PyJWT) |
| `async_asgi_testclient` | Unmaintained | `httpx.AsyncClient` + `ASGITransport` |
| `json_encoders` in model config | Deprecated in v2 | `@field_serializer` or `Annotated[T, PlainSerializer(...)]` |
| `.dict()` then `jsonable_encoder()` | v1 habit | `model_dump(mode="json")` |
| `Field(ge=18, default=None)` | Constraint contradicts default | Required or optional, not both |
| `x: T = Depends(...)` | Legacy form | `x: Annotated[T, Depends(...)]` |
| `try/except Exception` around a route body | Hides bugs | Catch the specific class, raise `HTTPException` |
| `BackgroundTasks` for critical work | No retry, dies with the worker | Celery / Arq / RQ |
| Sync ORM session inside `async def` | Blocks the loop | `AsyncSession` |
| `response_model=` that repeats the return annotation | Redundant, two places to keep in sync | Return annotation only |
| Deep cross-domain imports | Tight coupling | `from src.auth import service as auth_service` |
| One `BaseSettings` for the whole app | Every domain reads every var | One per domain |
| Mocking the DB in integration tests | Mock and prod drift apart | Real DB + `dependency_overrides` for auth / external services |
| Generator dependency typed `-> AsyncSession` | Wrong type, mypy fails | `-> AsyncIterator[AsyncSession]` |

## Quick reference

| Scenario | Solution |
|---|---|
| Non-blocking I/O | `async def` + `await` |
| Blocking I/O, no async client | `def` route |
| Sync library inside async route | `await run_in_threadpool(fn, *args)` |
| CPU-heavy work | Celery / Arq / RQ |
| Validate request against DB | Dependency that loads, checks, returns |
| Reuse validation | Chain dependencies |
| Inject a dependency | `Annotated[T, Depends(...)]` |
| Per-domain config | One `BaseSettings` per domain |
| Custom datetime output | `@field_serializer` |
| Short fire-and-forget task | `BackgroundTasks` |
| Reliable / scheduled / heavy task | Celery / Arq / RQ |
| JWT decode | PyJWT |
| Async DB | SQLAlchemy 2.0 `AsyncSession` |
| HTTP test client | `httpx.AsyncClient` + `ASGITransport` |
| Swap a dependency in tests | `app.dependency_overrides[dep] = fake` |
| Lint + format | `ruff check --fix` + `ruff format` |
