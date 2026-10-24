# Spec: URL Shortener v1

Status: ready-for-agent

## Problem Statement

People want to share long URLs in places where length matters or looks bad (chat, social posts, slides). They want a short URL that sends anyone who opens it on to the original page. People who create many Short Links also want to see which ones get used and how often, and to remove links they no longer want.

The person building this project also wants it to show real backend skills: a hot redirect path that holds up under load, buffered analytics, background jobs, rate limiting and token-based auth. The whole thing must be buildable in 3-4 working days.

## Solution

A web service where any Creator pastes a Destination URL and gets back a Short Link with a 7-character Short Code.

- Visitors who open a Short Link get a 302 redirect to the Destination URL, served from a Redis cache when possible (a separate cache Redis instance, see ADR 0005).
- Every Click is counted in Redis and flushed to Postgres every 60 seconds by Celery.
- Anonymous Creators need no Account. Their Short Links expire 10 days after creation.
- Creators who sign in to an Account get Short Links that never expire. They can list their Short Links, see each one's Click Count, and delete them.
- Every endpoint is rate limited.

It ships in three phases:
1. A FastAPI backend, tested through Swagger.
2. A React dashboard.
3. Deployment: the React app on Vercel, and the backend on Render behind Vercel rewrites.

## User Stories

### Creating Short Links

1. As an anonymous Creator, I want to paste a Destination URL and get a Short Link, so that I can share a short URL without signing up.
2. As an anonymous Creator, I want to see when my Short Link will expire, so that I know how long I can share it.
3. As an Account holder, I want to create Short Links while signed in, so that they are tied to my Account and never expire.
4. As a Creator, I want each new Short Link to get a new Short Code even if I (or someone else) already shortened the same Destination URL, so that Click Counts are never mixed between Short Links.
5. As a Creator, I want the Short Code to look random, so that people cannot guess other Short Links by counting.
6. As a Creator, I want Short Codes to be exactly 7 characters, so that Short Links are short and look consistent.
7. As a Creator, I want a clear error if my Destination URL is not http or https, so that I don't create a broken or dangerous link (javascript:, data:, file:).
8. As a Creator, I want a clear error if my Destination URL points at this service's own domain, so that Short Links cannot loop to other Short Links.
9. As a Creator, I want a clear error if my Destination URL is longer than 2048 characters, so that I know why it was rejected.
10. As a Creator, I want a clear error if I send an empty or malformed URL, so that I can fix my input.
11. As a Creator, I want the full Short Link URL in the response (not only the Short Code), so that I can copy and share it directly.

### Visiting Short Links

12. As a Visitor, I want opening a Short Link to send me to its Destination URL, so that I reach the page I wanted.
13. As a Visitor, I want the redirect to be fast, so that the Short Link doesn't feel slower than the real URL.
14. As a Visitor, I never want to be asked to sign in when I open a Short Link, so that sharing works for everyone.
15. As a Visitor, I want a "410 Gone" response when a Short Link has expired, so that I know it existed but is no longer active.
16. As a Visitor, I want a "404 Not Found" response for a Short Code that never existed, so that I know the link is wrong.
17. As a Visitor, I want an expired Short Link to stop working at its exact Expiry, even if cleanup has not run yet, so that Expiry is reliable.
18. As a Creator, I want every Click counted, including repeat Clicks from the same browser, so that my Click Count is accurate (hence 302, not 301).

### Click Counts

19. As an Account holder, I want to see the total Click Count for each of my Short Links, so that I know which ones are being used.
20. As an Account holder, I want the Click Count to include Clicks from the last few seconds, so that the number is current and not up to a minute behind.
21. As an Account holder, I want only me to see my Click Counts, so that my usage data stays private.
22. As an anonymous Creator, I accept that I cannot see Click Counts, so that the anonymous flow stays simple.

### Managing Short Links

23. As an Account holder, I want to list all my Short Links with their Destination URL, Short Link URL, creation time and Click Count, so that I can manage them in one place.
24. As an Account holder, I want to view one of my Short Links in detail, so that I can check its Click Count.
25. As an Account holder, I want to delete one of my Short Links, so that it stops redirecting.
26. As an Account holder, I want deletion to be accepted right away even though cleanup happens in the background, so that the request doesn't hang.
27. As an Account holder, I want to get "not found" when I try to view or delete someone else's Short Link, so that other people's Short Links stay private (no hint they exist).

### Accounts and auth

28. As a new Creator, I want to sign up with email and password, so that I can get an Account.
29. As a new Creator, I want a clear error if my email is already registered, so that I know to log in instead.
30. As a new Creator, I want my password stored only as a slow hash, so that a database leak doesn't expose it.
31. As an Account holder, I want to log in with email and password, so that I can reach my dashboard.
32. As an Account holder, I want to stay logged in for up to 7 days of use without re-entering my password, so that the dashboard is convenient.
33. As an Account holder, I want my short-lived access token refreshed silently, so that I'm not logged out every 15 minutes.
34. As an Account holder, I want logout to actually invalidate my refresh token on the server, so that a copied cookie stops working.
35. As an Account holder, I want a reused, already-rotated refresh token to be rejected, so that a stolen token is detected and blocked.
36. As an Account holder, I want my refresh token kept in an httpOnly cookie, so that JavaScript (and any XSS bug) cannot read it.
37. As an Account holder, I want to see who I'm logged in as, so that I know which Account I'm using.

### Abuse protection

38. As the operator, I want every endpoint rate limited, so that no one can hit any endpoint 1,000 times a second.
39. As the operator, I want anonymous requests limited per IP and signed-in requests limited per Account, so that many people behind one IP aren't punished for each other. Opening a Short Link has a high limit, so that a crowd on one shared IP (a mobile carrier, an office) can open a viral Short Link.
40. As the operator, I want the real Visitor IP read from the proxy's X-Forwarded-For header, so that rate limiting doesn't treat all traffic as one Vercel IP.
41. As the operator, I want login limited to 5 attempts per minute per IP and 10 per minute per email typed into the form, so that password guessing is slow even when it comes from many IPs.
42. As a client who hits a limit, I want a 429 response with a Retry-After header, so that I know when I can try again.
43. As the operator, I want anonymous shortening limited more tightly than Account shortening, and sign-up limited to 3 per minute per IP, so that spam bots can't flood the database or create Accounts to get a fresh shorten budget for each one.

### Background work

44. As the operator, I want Click Counts flushed from Redis to Postgres every 60 seconds, so that the redirect path never writes to Postgres.
45. As the operator, I accept losing at most about 60 seconds of Clicks if Redis crashes, so that the hot path stays cheap (see ADR 0001).
46. As the operator, I want expired Short Links deleted daily in the background, so that the database doesn't grow forever.
47. As the operator, I want deleting a Short Link to remove its database row, its cached redirect and its pending Click counter, so that nothing is left behind.

### Dashboard (phase 2)

48. As a Creator, I want a web page to shorten a URL, so that I don't need curl or Swagger.
49. As an Account holder, I want a dashboard that lists my Short Links with Click Counts, so that I can see everything at a glance.
50. As an Account holder, I want to delete a Short Link from the dashboard, so that I can manage links without the API.
51. As an Account holder, I want sign-up, login and logout pages, so that I can use my Account from the browser.
52. As a Creator, I want a copy button next to a new Short Link, so that sharing is one click.

### Local development and deployment (phases 1 and 3)

53. As the developer, I want one Docker Compose command to start the API, Celery worker, Celery beat, Postgres and both Redis instances (general and cache; the cache instance is added in ticket 04), so that local development matches production.
54. As the developer, I want database migrations, so that the schema changes safely across environments.
55. As a Visitor, I want Short Links on one clean public domain (the Vercel domain), so that links look trustworthy.
56. As the developer, I want the frontend, the API and the Short Links all served through one site, so that the refresh-token cookie is first-party and isn't blocked by the browser (see ADR 0004).

## Implementation Decisions

Terms follow `CONTEXT.md`: Short Link, Short Code, Destination URL, Creator, Account, Visitor, Click, Click Count, Expiry. Decisions follow ADRs 0001-0005.

### Stack
- Python + FastAPI, SQLAlchemy 2.0 + Alembic, Postgres, two Redis instances (general and cache, ADR 0005), Celery (worker + beat), React + Vite (TypeScript).
- Backend code follows the standard in `.claude/rules/fastapi.md`. The full library list, the folder structure (monorepo `backend/` + `frontend/`, backend grouped by layer in the `app` package because the project has one developer and a few small areas, ADR 0006; every other rule of `fastapi.md` applies), the per-area settings and the quality gates (ruff, mypy, ESLint, tsc) are recorded in `docs/project-structure.md`.
- API uses async database/Redis access (asyncpg, `redis.asyncio`); Celery tasks use sync access (psycopg v3, sync redis).
- Local development: Docker Compose for the backend (api, worker, beat, postgres, redis, redis-cache) with hot reload; the frontend runs natively with `npm run dev` and a Vite proxy.

### Modules

**Short Code generator** (deep module, pure logic)
- Interface: given a Destination URL and a counter value, return a 7-character Short Code.
- Hash the Destination URL concatenated with the counter value (SHA-256), Base62-encode the hash bytes, and keep 7 characters.
- Base62-encode the bytes *before* truncating, not the hex string.
- Alphabet: `0-9a-zA-Z`.

**Link service**
- Creates Short Links: validate the URL, take the next counter value from a Postgres sequence, generate the Short Code, and insert.
- On a unique-constraint conflict on Short Code, take the next counter value and retry (bounded retries, e.g. 5).
- Sets Expiry to 10 days after creation for anonymous Short Links, and leaves it null for Account Short Links.
- Lists Short Links, gets one Short Link, and requests deletion.
- Ownership check: a Short Link that belongs to another Account (or is anonymous) is treated as not found.

**Redirect handler** (hot path)
- Look up the Short Code in the cache Redis.
- On a miss, read Postgres and populate the cache (cache-aside). The cache entry holds the Destination URL and the Expiry.
- Cache TTL: for Short Links with an Expiry, the TTL ends at the Expiry. Account Short Links have no TTL and rely on eviction.
- The cache Redis has a `maxmemory` limit and `maxmemory-policy allkeys-lfu`. It holds only cache entries and "not found" markers. Everything else (Click counters, Celery queue, rate limits, refresh token IDs) lives in the general Redis with `noeviction` (ADR 0005, decided during ticket 01).
- Validate the Short Code with Pydantic first: exactly 7 characters from `0-9a-zA-Z`, otherwise 422 (a well-formed code that does not exist is 404). Malformed codes never reach the cache or Postgres.
- Compare the current time with the Expiry on every redirect. If expired, return 410.
- If the Short Code is unknown, return 404. Also cache a short-lived "not found" marker so repeated lookups of bad codes don't hit Postgres.
- On success: `INCR` the Short Link's Click counter in Redis, then return **302** with `Location`.
- The redirect handler never writes to Postgres.

**Click counter**
- Redis key `clicks:{short_code}` per Short Code in the general Redis, holding the pending (unflushed) Click count.
- The flush task finds the counters with `SCAN`, takes and resets each one atomically with `GETDEL`, then adds the values to Postgres in one transaction, so that no Clicks are lost between the read and the reset. Overlapping flushes are safe: `GETDEL` gives each count to one flush only.
- Reading a Click Count returns the Postgres stored count plus the pending Redis count.
- Accepted brief dip: a read that runs while a flush is between `GETDEL` and its Postgres commit sees that flush's Clicks in neither place, so that one response is low; the next read is right and no Click is lost. Avoiding it would need a lock across Redis and Postgres, which Click Counts (analytics) do not justify.
- Failures (decided in ticket 07): Click Counts are analytics, so an approximate count is acceptable.
  - General Redis down at a redirect: the redirect still answers 302 and that Click is lost (logged). If Redis was only hung, it may still run the INCR when it recovers; the client never retries, so a Click is never counted twice.
  - General Redis failing in the middle of a flush: the counts already taken in that flush are lost (within ADR 0001's accepted loss for Redis failures).
  - General Redis down when reading Click Counts (list, stats): 503 `Click Counts are unavailable right now`, never a too-low number.
  - Postgres down during a flush: the taken counts are put back in Redis (`INCRBY`) and the flush fails; beat runs it again every 60 seconds until Postgres is back.
  - Both Redis clients give up after 0.5 s (connect and each command), so a hung Redis takes the same fallback as a dead one instead of blocking the request.

**Rate limiter** (ticket 10)
- A limit is per client, never a cap on total traffic: many Visitors together can send 10,000 requests per second and all pass, while one IP that sends that much gets 429. Total capacity is a separate matter (the redirect is served from the cache Redis).
- Algorithm: sliding window counter (current and previous window, weighted), one atomic Lua script per check in the general Redis, from the `limits` library. A request that crosses a window boundary cannot get twice the limit.
- Key: the Account ID when the request carries a valid access token (the token is only decoded, never looked up in Postgres, so a flood costs no database work; a valid token of a deleted Account still gets its own counter, and the route then answers 401), otherwise the client IP. Each route group has its own counter.
- Sign-up and login are always counted by IP, even with a token: both are open to anyone, and otherwise a bot could count its sign-ups against the Account it just made and get a new budget for every Account.
- IPv6 clients are counted per /64 network (an ISP gives one user a whole /64), and an IPv4 address shown in IPv6 form (`::ffff:a.b.c.d`) counts as that IPv4 address.
- The client IP: `X-Forwarded-For` is a header anyone can send, so its first address counts only on a request that carries the proxy secret (header `X-Origin-Secret`, equal to `RATELIMIT_PROXY_SECRET`). Vercel adds that header to every rewrite (ticket 13, ADR 0004). Without it, or when `RATELIMIT_PROXY_SECRET` is unset or empty, the address that connected is used. Uvicorn's own proxy-header handling stays off (`FORWARDED_ALLOW_IPS` is not set).
- Limits per minute (environment variables with the `RATELIMIT_` prefix; tests lower them):

  | Endpoint group | Key | Limit |
  |---|---|---|
  | redirect | IP or Account | 1000 |
  | shorten (anonymous) | IP | 10 |
  | shorten (Account) | Account | 30 |
  | login | IP | 5 |
  | login, per email typed in the form | the email (lowercased, hashed) | 10 |
  | sign-up | IP | 3 |
  | all other endpoints (list, stats, delete, refresh, logout, me, health) | IP or Account | 60 |

- Why these numbers: the redirect limit only has to stop a script, not ration real clicks, and many real Visitors share one IP (mobile carriers put hundreds to thousands of users behind one address). Sign-up is tight because every Account gets its own shorten budget. A per-email login limit slows password guessing from many IPs; the cost is that someone can lock one email's login for a minute.
- When over a limit: 429 `{"detail": "Too many requests"}` with a `Retry-After` header (whole seconds, at least 1) from the library's window statistics.
- Failure (decided in ticket 10): the general Redis down or hung makes the limiter fail open. Requests go through and a warning is logged, the same rule as sign-in in ticket 15: a limiter outage must not take the site down.
- Not covered in v1: a bot that rotates through thousands of IPs gets a fresh budget on each. Options for later: a CAPTCHA (Cloudflare Turnstile) on anonymous shorten, or Vercel Firewall rules in front of the backend.

**Auth** (ADR 0003)
- Sign-up and login use email + password. Sign-up takes JSON `{ email, password }`. Login takes form fields (`username` holds the email, `password`), because Swagger's Authorize box posts a form (FastAPI `OAuth2PasswordBearer`), so Swagger can sign in with no frontend. Passwords are hashed with argon2. A password must be 8 to 128 characters (no character-class rules); the maximum stops a huge password from costing the server CPU on every hash. Email is stored lowercase, so the same address in another case is a duplicate (409).
- Access token: JWT, 15 minutes, returned in the response body. The frontend keeps it in memory and sends it as `Authorization: Bearer`.
- Refresh token: JWT with a unique ID (`jti`), 7 days, set as an httpOnly, Secure, SameSite=Lax cookie scoped to the auth path.
- Each `jti` is stored in Redis with a TTL equal to the token lifetime.
- On refresh: check that the `jti` exists, delete it, then issue a new access token and a new refresh token (rotation). A `jti` that isn't in Redis is rejected.
- Logout deletes the `jti` and clears the cookie.
- General Redis down (ticket 15): it costs only the refresh token, never sign-in, because the access token needs no Redis.
  - Login (correct password) and sign-up: 200 / 201 with an access token and no refresh cookie (logged). The Account signs in again when the access token expires. A refresh token is never stored later.
  - Refresh: 503 `Refresh is unavailable right now`. Nothing was spent, so the same cookie works again once Redis is back. If Redis fails after the `jti` was deleted, the reply is 200 with an access token and no new cookie; the old cookie is spent and gets 401 later.
  - Logout: still 204 and the cookie is cleared, but the `jti` cannot be deleted (logged); it ends with its 7-day TTL. Accepted: a copied cookie keeps working until then, only during an outage.
  - The access-token check never uses Redis, so signed-in requests keep working.

**Background tasks (Celery)**
- `flush_click_counts`: every 60 seconds (beat). Moves pending Redis counts into Postgres.
- `delete_expired_links`: daily at 00:00 UTC (beat). Deletes Short Links whose Expiry has passed, their cache keys (cache Redis) and their counter keys (general Redis). A Short Link counts as expired when the current time is at or past its Expiry, the same check as the redirect's 410, so it goes from the exact moment the redirect calls it expired. Account Short Links have no Expiry and are never deleted. The schedule is a crontab, not a 24-hour interval, because an interval restarts its count every time beat restarts. The rows go first, then the cache keys, then the counter keys. No retry: an expired Short Link already answers 410, so a failed run harms nothing and the next day's run deletes it. A Redis failure after the rows are gone leaves only harmless keys: the cache entry's TTL already ended at the Expiry, and the next flush clears a leftover counter.
- `delete_link`: queued when an Account deletes a Short Link. Deletes the row, the cache key and the counter key. The Short Link may keep redirecting until this task runs, which is normally a few seconds (an accepted trade-off). The row goes first, then the cache key, then the counter key. Every step is a no-op when already done, so the task retries with backoff (capped at 10 minutes) and no retry limit while Postgres or the cache Redis is unreachable: giving up would leave an Account's Short Link cached with no TTL. A retry is queued in the general Redis, so a general Redis outage drops the task instead; that is harmless, because the counter key is the last step and the next flush clears a leftover counter. Accepted risks, each a window of milliseconds: a redirect that read the row just before it was deleted can cache the Short Link again right after the cache key is removed, and a worker crash between the row and the cache key loses the task; in both cases the deleted Short Link keeps redirecting until its cache entry is evicted.

**URL validation**
- Only the `http` and `https` schemes.
- Must have a host.
- The host must not be the service's own public domain (configured).
- At most 2048 characters.

### Schema
Table names are singular (`fastapi.md`, renamed by migration 0005).
- **account**: id, email (unique, stored lowercase), password_hash, created_at.
- **link**: short_code (primary key, 7 chars), destination_url, account_id (nullable FK → account, `ON DELETE RESTRICT`: an Account's links, and their Redis copies, must be deleted first; index on `(account_id, created_at)` for the list), created_at, expires_at (nullable; set only for anonymous), click_count (bigint, default 0; the flushed total).
- **Postgres sequence**: the counter used as hash input for Short Code generation.

### API contract

All JSON endpoints are under `/api/v1` (a breaking change ships as `/api/v2`). That includes the redirect `GET /api/v1/urls/{short_code}`. The public domain maps `/{short_code}` to it with a Vercel rewrite (ADR 0004), so the backend path never shows in the Short Link a Creator shares. Resource paths are nouns (`/urls`); the HTTP method is the verb. Every error body is `{ "detail": "<message>" }`. Swagger (`/docs`) is served only when `ENVIRONMENT=local`; production hides it.

| Method | Path | Auth | Success | Errors |
|---|---|---|---|---|
| POST | `/api/v1/urls` `{ url }` | optional (no token: anonymous; a token sent but rejected: 401) | 201 `{ short_code, short_url, destination_url, created_at, expires_at }` | 401, 422 validation, 429 |
| GET | `/api/v1/urls` | required | 200 list of `{ short_code, short_url, destination_url, created_at, click_count }` | 401, 429 |
| GET | `/api/v1/urls/{short_code}/stats` | required, owner | 200 same shape | 401, 404, 429 |
| DELETE | `/api/v1/urls/{short_code}` | required, owner | 202 Accepted | 401, 404, 429 |
| POST | `/api/v1/auth/signup` `{ email, password }` | — | 201, plus access token and refresh cookie (no cookie while the general Redis is down) | 409 email taken, 422, 429 |
| POST | `/api/v1/auth/login` form fields `username` (the email), `password` | — | 200, plus access token and refresh cookie (no cookie while the general Redis is down) | 401, 429 |
| POST | `/api/v1/auth/refresh` | refresh cookie | 200 new access token, rotated cookie (no new cookie if the general Redis fails after the old token was spent) | 401, 429, 503 general Redis down |
| POST | `/api/v1/auth/logout` | refresh cookie | 204 | 429 |
| GET | `/api/v1/auth/me` | required | 200 `{ email, created_at }` | 401, 429 |
| GET | `/api/v1/health` | — | 200 `{ postgres, redis }`, each `"ok"` or `"down"` | 503 same body when either is down, 429 |
| GET | `/api/v1/urls/{short_code}` | — | 302 `Location` | 404, 410, 422 malformed Short Code, 429 |

### Deployment topology (ADR 0004)
- React app on Vercel. FastAPI, Celery worker, Celery beat, Postgres and two Redis (Key Value) instances on Render.
- Vercel rewrites forward `/api/*` to Render, and `/:short_code` to `/api/v1/urls/:short_code` on Render.
- The public base URL used in `short_url` is configuration (`LINKS_PUBLIC_BASE_URL`). In production it is the Vercel domain. In local development it is the backend redirect route, `http://localhost:8000/api/v1/urls`, so a copied Short Link works without a proxy.

### Load targets (non-functional requirements)

Stated by the Creator on 2026-10-24: the design should be able to reach **100 million daily active users, 1 billion reads
(redirects) a day, and 1 to 5 billion Short Links stored in total.** A single deployed instance cannot reach this; the
requirement is that the design shows *how* it would, with measured numbers (`docs/load-testing.md`).

Derived numbers (the assumptions are mine, with their reasons; change them if they are wrong):

| Quantity | Value | Reason |
|---|---|---|
| Average redirects per second | about 11,600 | 1,000,000,000 reads / 86,400 s |
| Peak redirects per second | about 35,000 | 3 times the average: traffic is not flat over a day (common rule of thumb, not measured) |
| Reads per user per day | 10 | 1 billion reads / 100 million daily users |
| New Short Links per second | about 120 average, 350 peak | 100 reads for every write (a Short Link is created once and opened many times) |
| Short Code space | 62^7, about 3.5 trillion | 5 billion links fill 0.14% of it, so a new code collides about once in 700 tries and the collision retry (ticket 02) handles it |
| Storage for 5 billion links | about 2.5 TB | about 500 bytes a row (code, URL up to 2048 characters on average much shorter, dates, counts, index) |

Latency a Visitor should feel at the server: 99 of 100 redirects under 100 ms, 95 of 100 under 50 ms; creating a Short Link: 99
of 100 under 300 ms. Under 0.1% of requests may fail. Method, tools and results: `docs/load-testing.md`.

### Build order
1. Backend, verified through Swagger.
2. React dashboard.
3. Deployment.

## Testing Decisions

- **Good tests check external behavior**: HTTP status codes, response bodies and headers, and what a later request observes. They do not assert on internal function calls. Redis keys, TTLs and Postgres query counts are checked only where that is the behavior being built (the redirect cache in ticket 04, the refresh-token keys in ticket 05), and then through the smallest possible look. Expected values are literals from this spec, never read from the code under test (see `.claude/rules/testing.md`).
- **Seam 1, the HTTP API (main seam)**: pytest with an async HTTP client against the FastAPI app, using real Postgres and real Redis from Docker Compose (no mocks). A failure that cannot be produced otherwise (an unreachable Redis or Postgres, a refused write) is simulated by swapping the injected client with `app.dependency_overrides`. It covers shortening, validation, redirect (302/404/410), Click Counts, listing, ownership, deletion, sign-up/login/refresh/logout/rotation and reuse rejection, rate limiting (with lowered limits from configuration), and the 429 + Retry-After response. A rate limit counter lives in Redis and expires by Redis's clock, which `time-machine` cannot move, so rate limit tests move time by shortening the expiry of the counters.
- **Seam 2, Celery task functions**: tests call `flush_click_counts`, `delete_expired_links` and `delete_link` directly as plain functions (no worker, no beat), then check the effect through Seam 1. Examples: Click Count unchanged after a flush; an expired Short Link returns 404 after cleanup; a deleted Short Link returns 404.
- **Clock control**: a time-freezing library (`time-machine`) moves "now" forward to test the 10-day Expiry, the 15-minute access token and the 7-day refresh token, with no clock seam added to the code.
- **Short Code collision path**: tested through Seam 1 by forcing a conflict (pre-inserting the codes the next counter values would produce; the generator is not patched) and asserting that creation still succeeds with a different Short Code.
- **Isolation**: each test gets a clean database and flushed Redis instances (general and cache).
- **Prior art**: none. This is a new repo, so these tests set the pattern.
- **Frontend**: no automated tests in v1. It is checked by hand.
- **CI**: GitHub Actions runs the backend checks and tests on every pull request and push to `main` when backend files change (ticket 14); the frontend workflow runs ESLint, `tsc` and the build (ticket 11). CI only reports; there is no branch protection.

## Out of Scope

- Custom Short Codes (removed during design).
- Editing a Short Link's Destination URL.
- Detailed analytics (clicks over time, referrer, country, device). Only the total Click Count is in scope.
- Moving anonymous Short Links to an Account after sign-up.
- Email verification, password reset, OAuth/social login.
- Malicious-URL checks (e.g. Google Safe Browsing).
- Zero-loss Click counting (Redis persistence or a durable queue).
- Multiple backend instances or horizontal scaling.
- Custom domains.

## Further Notes

- The frontend has automated tests (decided in ticket 11): Vitest for logic and components, Playwright in a real browser against the real stack. `.claude/rules/testing.md` applies to frontend tickets too. (This spec once listed them as out of scope.)

- The time budget is 3-4 days at about 6-7 hours/day. Prefer the simplest implementation that meets each decision.
- The build order puts deployment last, so cookie, proxy and real-IP behavior (ADR 0004) is first exercised on the final day. Leave time for it.
- Render background workers (Celery worker and beat) may not be on the free tier. Check pricing at deploy time.
- `docs/current_idea.md` is an early draft and is superseded by this spec, `CONTEXT.md` and `docs/adr/`.
