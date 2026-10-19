# Buffer Click Counts in Redis, flush to Postgres with Celery

Redirects are the hot path and get far more traffic than shortening, so writing to Postgres on every Click would make the database the bottleneck. Each Click increments a per-Short-Link counter in Redis; a Celery periodic task flushes the counters to Postgres every 60 seconds. When an Account reads a Click Count, the API returns the Postgres value plus the unflushed Redis value, so the number is always current.

## Consequences

- If the general Redis crashes between flushes, up to ~60 seconds of Clicks are lost. This is accepted: Click Counts are analytics, not money. The same holds for a worker killed after taking the counters and before writing them, and for the general Redis failing in the middle of a flush.
- "Current" has one exception: a read during a flush, between taking a counter and committing it to Postgres, can be low for that one response. No Click is lost; the next read is right.
- While the general Redis is down, redirects still work but their Clicks are not counted, and reading Click Counts answers 503 (ticket 07).
- If Postgres is down during a flush, the taken counts are put back in Redis; beat's 60-second schedule is the retry, so no separate retry logic exists.
- If the worker or beat is down, counters keep growing in Redis and Click Counts stay correct; Postgres catches up at the next flush.
- Deployment needs a Celery worker and beat scheduler running alongside the API.
