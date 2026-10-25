# Shorty: design

This file explains how Shorty is built and why. To run it, test it or deploy it, read the [README](README.md).

## Contents

- [The system at a glance](#the-system-at-a-glance)
- [Words used here](#words-used-here)
- [What the design had to meet](#what-the-design-had-to-meet)
- [The life of a Short Link](#the-life-of-a-short-link)
- [Accounts and sign-in](#accounts-and-sign-in)
- [Decisions](#decisions)
- [Data model](#data-model)
- [When a part fails](#when-a-part-fails)
- [What Shorty does not do](#what-shorty-does-not-do)
- [Known limits of the free hosting](#known-limits-of-the-free-hosting)

## The system at a glance

![Shorty runs on Vercel, one Render container, Neon Postgres, a general Redis on Aiven and a cache Redis on Upstash.](.github/assets/diagrams/architecture.png)

Each part has one job.

- Vercel serves the React app and is the only public address. It forwards `/api/*` and every Short Link (`/` plus 7
  characters) to the API, and adds a secret header to each forwarded request. The browser only ever talks to one site.
- Render runs one container with three processes: the FastAPI API, a Celery worker and Celery beat (the scheduler). The API
  answers requests. The worker runs background jobs. Beat starts two jobs on a timer: the Click flush every minute and the
  cleanup of expired Short Links every day.
- Neon Postgres holds Accounts and Short Links. It is the source of truth.
- The general Redis (Aiven Valkey) holds data that exists nowhere else: pending Click counters, rate limit counters, the
  Celery queue and refresh token IDs.
- The cache Redis (Upstash) holds copies of Short Link rows so a redirect can skip Postgres. Losing it costs speed, never
  data.
- GitHub Actions calls `/api/v1/health` every 10 minutes so the free Render container does not go to sleep.

On your own machine, Docker Compose starts the same parts, and the Vite dev server does the job that Vercel does online.
The README shows how.

## Words used here

| Term | Meaning |
|---|---|
| Short Link | A short URL that stands in for one long URL |
| Short Code | The 7 characters at the end of a Short Link. The system makes it; a Creator never picks it |
| Destination URL | The long URL a Short Link points to |
| Expiry | The moment a Short Link stops working: 10 days after creation for an anonymous Short Link, never for an Account's |
| Creator | A person who makes a Short Link, signed in or not |
| Account | A registered identity a Creator can sign in with. It is optional |
| Visitor | Anyone who opens a Short Link. A Visitor never has to sign in |
| Click | One Visitor opening a Short Link and being sent on to its Destination URL |
| Click Count | The number of Clicks a Short Link has. Only the Account that owns it can see it |

## What the design had to meet

Five requirements shaped the rest of this file.

- A redirect must be fast and cheap. Far more people open Short Links than make them, so the redirect is the hot path and
  should not wait for a database write.
- An anonymous Short Link expires 10 days after it is made. An Account's Short Link never does.
- Every route is rate limited, because anyone on the internet can call it.
- Hosting must cost $0. Free plans sleep, have no background worker type, and lose data in some places, and the design has
  to work with that.
- The repository is public, so a stranger must be able to run it and deploy it without paying.

## The life of a Short Link

### Making one

1. The Creator sends a Destination URL (http or https, at most 2048 characters). A signed-in Creator also sends a token.
2. The API asks Postgres for the next number from a counter, hashes the Destination URL together with that number, and
   turns the hash into 7 characters of `0-9a-zA-Z`.
3. It inserts the row. If the Short Code already exists, the insert does nothing and the API tries again with the next
   counter value, up to 5 times. After 5 failures it answers with an error.
4. An anonymous Short Link gets an Expiry of now plus 10 days. An Account's Short Link gets no Expiry.

### Opening one

![A request is rate limited, then looked up in the cache Redis; on a miss the row comes from Postgres and is cached; the Visitor gets a 302 and a Click is counted.](.github/assets/diagrams/redirect.png)

1. The Visitor opens `/<code>`. Vercel forwards it to the API.
2. The rate limiter runs first (1000 requests a minute per IP). A limited request never reaches the cache or Postgres.
3. The API looks in the cache Redis. A hit returns the Destination URL and the Expiry without touching Postgres.
4. On a miss, it reads the row from Postgres and stores it in the cache. The cache entry is set to end at the Expiry. An
   Account's Short Link has no Expiry, so its entry has no end time.
5. If Postgres has no such code, the API stores a short "not found" marker for 60 seconds. Bots that try random codes then
   hit the cache, not Postgres.
6. An expired Short Link answers 410. An unknown one answers 404. A malformed code answers 422. None of these count a Click.
7. Otherwise the API adds one to the Click counter in the general Redis and answers `302` with the Destination URL. It uses
   302, not 301, so browsers do not remember the redirect and every Click reaches the server.

### Counting Clicks

![Each Click adds one to a counter in Redis. Every 60 seconds the worker moves the counters into Postgres.](.github/assets/diagrams/clicks.png)

- A Click adds one to `clicks:<code>` in the general Redis. Nothing is written to Postgres.
- Every 60 seconds beat starts `flush_click_counts`. For each counter it reads and resets the value in one command
  (`GETDEL`), then adds the values to `click_count` in Postgres in one transaction. A Click that arrives during the flush
  lands in a fresh counter, so it is never lost and never counted twice.
- The Click Count a Creator sees is `click_count` plus the counter still waiting in Redis, so the number is current.
- If Postgres is down during a flush, the values are put back with `INCRBY` and the next run tries again.

### Deleting and expiring

- A Creator deletes a Short Link with `DELETE`. The API answers 202 at once and queues a job. The job deletes the row
  first, then the cache entry, then the pending Click counter. The row goes first: if the cache entry went first, a redirect
  in between would read the row and cache it again.
- Every day at 00:00 UTC, beat starts a job that deletes every Short Link whose Expiry has passed, from all three places. An
  Account's Short Link has no Expiry, so it is never matched.

## Accounts and sign-in

![Log in returns a 15-minute access token and a 7-day refresh cookie. When the access token ends, the refresh route spends the cookie once and issues a new pair.](.github/assets/diagrams/auth.png)

- A password is stored as an argon2id hash. The login error never says whether the email or the password was wrong.
- Log in returns two tokens. The **access token** is a JWT that lasts 15 minutes. It comes in the response body, the React
  app keeps it in memory only, and sends it in the `Authorization` header. The **refresh token** lasts 7 days and travels
  only in an `httpOnly`, `Secure`, `SameSite=Lax` cookie that the browser sends only to the auth routes.
- When the access token ends, the app calls the refresh route. The server removes the token's ID from the general Redis in
  the same command that reads it (`GETDEL`), then issues a new pair. A token that was already used finds nothing and is
  refused. Several requests that fail at once share one refresh.
- Logout removes the stored ID and clears the cookie.

## Decisions

Each decision says what the problem was, what was chosen, why, and what it costs.

### Click Counts are buffered in Redis

- **Problem.** A write to Postgres on every redirect would make the database the bottleneck on the busiest path.
- **Choice.** Count in Redis, flush to Postgres every 60 seconds with Celery.
- **Why.** `INCR` is cheap, and the flush turns thousands of writes into one `UPDATE` per Short Link per minute.
- **Cost.** If the general Redis crashes, up to about 60 seconds of Clicks are lost. Click Counts are analytics, not money,
  so this is accepted. While the general Redis is down, redirects still work but are not counted, and reading a Click Count
  answers 503.

### A Short Code is a truncated hash with a counter

- **Problem.** A Short Code should be short, unguessable in order, and different for each Short Link.
- **Choice.** Hash the Destination URL with a Postgres counter, encode in Base62, keep 7 characters.
- **Why.** 62 to the power of 7 is about 3.5 trillion values, so a collision is rare. The counter makes every input
  unique, so the same URL gets a new code each time and two Creators never share a Click Count.
- **Cost.** A collision still can happen, so the column is unique and the insert retries (up to 5 times).
- **Rejected.** A plain counter in Base62 makes codes that come in order and are easy to guess. A hash of the URL alone
  gives the same code to everyone who shortens that URL.

### JWT access tokens with rotating refresh tokens

- **Problem.** The page needs a sign-in that survives a reload, with a logout that really ends the session.
- **Choice.** A 15-minute access JWT in memory, and a 7-day refresh token in an `httpOnly` cookie. The refresh token's ID
  lives in Redis and is spent on each use.
- **Why.** A token kept in `localStorage` can be stolen by a script injected into the page. A token in memory is gone on
  reload, and the cookie brings it back. Because the ID is in Redis, logout and reuse detection work.
- **Cost.** Refresh depends on the general Redis. While it is down, sign-in still works but returns no refresh cookie,
  refresh answers 503, and logout clears the cookie but cannot revoke the stored ID, which ends by itself after 7 days.
- **Rejected.** Server sessions in Redis are simpler, but the JWT pattern was chosen because it is the common one.

### All traffic goes through Vercel, and the API trusts only Vercel

- **Problem.** The refresh cookie must be first-party, and the API must know the Visitor's real IP for rate limiting.
- **Choice.** Vercel rewrites `/api/*` and `/<7 characters>` to the API, so the browser sees one site. Vercel adds a secret
  header, `x-origin-secret`. The API reads `X-Forwarded-For` only on a request that carries the secret.
- **Why.** Vercel's outgoing addresses are not fixed, and anyone can send a made-up `X-Forwarded-For`, so an address
  cannot be the proof. A shared secret can.
- **The origin lock.** With the secret set, every route except `/api/v1/health` answers 403 to a request without it. Seen
  on the live site: requests sent straight to the Render address arrive from many different addresses, so 70 of them were
  never refused. Through Vercel the limit counted exactly (60 answered, then 429). The health route stays open because the
  host's own probe cannot send the secret.
- **Cost.** A redirect makes one extra hop. Uvicorn's own forwarded-header handling must stay off, because trusting it would
  skip the secret.

### Two Redis instances

- **Problem.** The redirect cache and the other Redis data need opposite memory policies.
- **Choice.** The general Redis never evicts (`noeviction`). The cache Redis has a memory limit and drops the least-used
  keys first (`allkeys-lfu`).
- **Why.** The cache is a copy of Postgres, so losing an entry is harmless and it should be dropped under pressure. Click
  counters, the Celery queue, rate limit counters and refresh token IDs exist nowhere else, so a full Redis must fail loudly
  and never drop a key. One instance would force a compromise, and every compromise policy can evict something that matters.
- **Cost.** One more service to run. It also isolates failures: if the cache Redis is down, redirects read Postgres while
  Clicks and background jobs keep working.

### Rate limits count by Account or IP

- **Problem.** Every route can be called by anyone, and an Account must not be able to buy a fresh budget by making more
  Accounts.
- **Choice.** Requests per minute, counted per client. A client is the Account when the request has a valid access token,
  otherwise the IP.

  | Route group | Limit |
  |---|---|
  | Open a Short Link | 1000 per IP |
  | Make a Short Link, anonymous | 10 |
  | Make a Short Link, signed in | 30 |
  | Log in | 5 per IP, and 10 per email typed |
  | Sign up | 3 per IP |
  | Everything else | 60 |

- **Why.** The redirect limit is high because many Visitors share one IP (mobile networks, offices), and it only has to stop
  one script. Log in and sign up always count by IP, because a token proves nothing on those routes. The login is also
  counted per email, so many IPs guessing one password are slowed. An IPv6 client gets a whole `/64` network, so all
  addresses in one `/64` share one counter.
- **Cost.** The counters live in the general Redis. If it is down, the limiter lets requests through, so a Redis outage does
  not take the whole site down.

### Free hosting in one container

- **Problem.** The project must run for $0, and free plans do not offer a worker.
- **Choice.** The API, the worker and beat run together in one free Render service, started by one script. The script runs
  the migration first, then starts the three processes, and exits if any of them stops, so Render restarts the whole
  container.
- **Why.** A free Render service has no worker type and no pre-deploy command. The worker runs a single process because the
  free instance has little memory.
- **Where the data lives.** Render's free Postgres is deleted after 30 days and its free Key Value is emptied by every
  restart, so Postgres is on Neon, the general Redis is on Aiven, and the cache Redis is on Upstash.
- **Cost.** See [Known limits](#known-limits-of-the-free-hosting). The design already tolerates a sleeping container: the
  counters keep growing in Redis, and Postgres catches up at the next flush.

### Backend code is grouped by layer

- **Problem.** Where should the files go?
- **Choice.** One folder per kind of file (`routers`, `services`, `models`, `schemas`, `dependencies`, `constants`,
  `exceptions`, `tasks`, `core`), one file per area inside each.
- **Why.** Grouping by domain solves the problems of big teams and many areas. This project has one developer and three
  small areas (auth, links, health), and a by-domain tree cost more than it gave.
- **Cost.** One feature is spread over several folders. Move to by-domain when the team grows past two developers, the areas
  pass five or six, or one change keeps touching four or five folders.

## Data model

Two tables and one sequence, in Postgres:

| Table | Column | Type | Notes |
|---|---|---|---|
| `account` | `id` | bigint | primary key |
| | `email` | varchar(254) | unique, stored in lowercase |
| | `password_hash` | text | argon2id |
| | `created_at` | timestamptz | |
| `link` | `short_code` | varchar(7) | primary key |
| | `destination_url` | text | |
| | `account_id` | bigint | null for an anonymous Short Link; foreign key to `account.id`, `ON DELETE RESTRICT` |
| | `created_at` | timestamptz | |
| | `expires_at` | timestamptz | null means it never expires |
| | `click_count` | bigint | Clicks already flushed, starts at 0 |

- The `short_code_counter` sequence feeds the Short Code hash.
- An index on `link (account_id, created_at)` serves the list of an Account's Short Links, newest first.
- The Short Code is unique and never null, so it is the primary key and `link` has no separate `id`.
- `RESTRICT` is deliberate. `CASCADE` would delete rows but leave cache entries and Click counters in Redis, and the Short
  Links could keep redirecting. Every Short Link has to go through the delete job first.

In Redis:

| Instance | Key | Holds |
|---|---|---|
| general | `clicks:<code>` | Clicks not yet flushed |
| general | `refresh:<jti>` | The Account ID, for one refresh token, ends after 7 days |
| general | `ratelimit...` | Rate limit counters |
| cache | `link:<code>` | The Destination URL and Expiry, or the `not-found` marker |

## When a part fails

| Part down | What still works | What does not |
|---|---|---|
| Cache Redis | Redirects, read from Postgres | Redirects are slower |
| General Redis | Redirects, sign-in, making Short Links (the rate limiter lets requests through) | Clicks are not counted, Click Counts answer 503, refresh answers 503 |
| Postgres | Redirects for Short Links that are in the cache | Making, listing and deleting Short Links, sign-in, cache misses |
| Worker or beat | Everything, because counters keep growing in Redis | Postgres falls behind until they return |

## What Shorty does not do

No custom domains, custom Short Codes, QR codes or sharing buttons. Analytics are only the total Click Count. There is no
email verification and no password reset.

## Known limits of the free hosting

These limits come from the free plans as they were on 2026-10-25. Plans change, so check the plan pages before you rely on
a number.

- The API sleeps after 15 minutes without a request, and the next one waits about a minute. The keep-alive workflow
  prevents that, but GitHub may run it late, and turns scheduled workflows off after 60 days without repository activity.
- The Click flush and the daily cleanup run only while the container is awake.
- Aiven saves Redis to disk every 10 minutes. If it restarts, up to 10 minutes of Click counters and refresh tokens can be
  lost, and people have to sign in again. Aiven also switches a free service off when it is not used.
- Upstash allows 500,000 commands a month. After that the cache stops answering and the API reads Postgres for every
  redirect.
- Neon sleeps when idle, so the first query after a quiet time is a little slower.
- The Render instance has 0.1 CPU and 512 MB of memory. The three processes use about 260 MB when idle.
- Vercel Hobby is for personal, non-commercial use, so do not load test it.
