# 04: Redirect cache

**What to build:** The redirect stops hitting Postgres for popular Short Links. Cache-aside: look up the Short Code in the cache Redis (a new `redis-cache` Compose service, `CACHE_REDIS_URL`, ADR 0005); on a miss, read Postgres and store {Destination URL, Expiry}. For Short Links with an Expiry, the cache key's TTL ends at the Expiry; Account Short Links have no TTL and rely on eviction. Unknown Short Codes store a short-lived "not found" marker (e.g. 60s) so bots probing random codes don't hit Postgres. The cache Redis has a maxmemory limit and `allkeys-lfu` eviction; the main Redis keeps `noeviction`. Visitor-visible behavior (302/404/410) is unchanged.

**Blocked by:** 03

**Status:** ready-for-agent

- [ ] Second redirect for the same Short Code is served without a Postgres query
- [ ] Cached entry carries the Expiry; an expired link returns 410 even if served from cache
- [ ] Cache TTL ≤ time left until Expiry for anonymous links
- [ ] Repeated requests for an unknown code within the marker TTL don't query Postgres
- [ ] `redis-cache` service runs with a maxmemory limit and `allkeys-lfu` (Compose config); `CACHE_REDIS_URL` / `TEST_CACHE_REDIS_URL` in `.env.example`; tests flush it per test too; README lists the new service
- [ ] If the cache Redis is down, the redirect falls back to Postgres (degraded, not broken)

## Agent verifies
- All 02/03 redirect tests still pass unchanged (behavior preserved).
- New tests: count Postgres queries (SQLAlchemy event hook or similar) → first redirect 1 query, second 0; unknown code twice → 1 query.
- `time-machine` test: cached link still returns 410 once past Expiry.

## You verify
- `docker compose exec redis-cache redis-cli CONFIG GET maxmemory-policy` → `allkeys-lfu`; the same command on `redis` → `noeviction`.
- Open a Short Link twice, then in `docker compose exec redis-cache redis-cli` run `KEYS *` and see a cache entry for that code; `TTL <key>` shows ≤ 10 days.
- `docker compose stop postgres`, open the same Short Link again → still 302 (served from cache). Start Postgres again.
