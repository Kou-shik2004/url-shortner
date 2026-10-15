# Buffer Click Counts in Redis, flush to Postgres with Celery

Redirects are the hot path and get far more traffic than shortening, so writing to Postgres on every Click would make the database the bottleneck. Each Click increments a per-Short-Link counter in Redis; a Celery periodic task flushes the counters to Postgres every 60 seconds. When an Account reads a Click Count, the API returns the Postgres value plus the unflushed Redis value, so the number is always current.

## Consequences

- If Redis crashes between flushes, up to ~60 seconds of Clicks are lost. This is accepted: Click Counts are analytics, not money.
- Deployment needs a Celery worker and beat scheduler running alongside the API.
