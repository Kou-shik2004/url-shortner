# Two Redis instances: main state and redirect cache

Redis holds two kinds of data with opposite needs. The redirect cache is a copy of Postgres: losing any entry is harmless, so it should evict freely under memory pressure. Everything else (pending Click counters, the Celery queue, rate-limit counters, refresh token IDs) is the only copy of its data and must never be evicted. Eviction policy is set per instance, so one instance forces a compromise (`volatile-lfu`, which can still evict refresh token IDs). We therefore run two instances:

- **general Redis** (`REDIS_URL`): Click counters, Celery broker, rate limits, refresh token IDs. `maxmemory-policy noeviction`: if memory ever fills, writes fail loudly instead of silently dropping data.
- **cache Redis** (`LINKS_CACHE_REDIS_URL`, a links setting): redirect cache entries and "not found" markers only. A `maxmemory` limit with `allkeys-lfu`, so popular Short Links stay cached and rare ones are dropped.

## Considered options

- One instance with `allkeys-lfu` (the original spec): can evict Click counters and Celery messages, breaking ADR 0001.
- One instance with `volatile-lfu`: protects keys without a TTL, but refresh token IDs have a TTL and can be evicted, logging Account holders out.
- One instance per feature (three or more): no benefit, since all non-cache data needs the same "never evict" treatment.

## Consequences

- Failure isolation: if the cache Redis is down or full, redirects fall back to Postgres while Clicks and background jobs keep working.
- One more service in Docker Compose and one more Key Value instance on Render (check pricing at deploy time).
