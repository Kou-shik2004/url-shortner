# 08: Delete Short Link

**What to build:** An Account deletes one of its Short Links. The API returns 202 Accepted immediately and queues a `delete_link` Celery task that removes the database row, the redirect cache entry and the pending Click counter. After the task runs, the Short Link returns 404. Until then it may still redirect (an accepted trade-off). Deleting someone else's or an unknown Short Link returns 404.

**Blocked by:** 07

**Status:** done

- [x] `DELETE /api/v1/urls/{code}` → 202 for own link; 404 for another Account's, anonymous, or unknown; 401 without a token
- [x] `delete_link` task (in `app/tasks/links.py`) removes the row, cache key and counter key
- [x] After the task: redirect → 404; the link is gone from `GET /api/v1/urls`
- [x] Deleting the same link twice is safe (second call 404, task is idempotent)
- [x] Decided during this ticket (spec "Background tasks"): only the owning Account can delete; an anonymous Short Link has no owner, so nobody can delete it and it goes at its Expiry (ticket 09). Until the task runs, the route only queues and the link still redirects. The task deletes the row first, then the cache key, then the counter key, and retries with backoff (capped at 10 minutes) and no limit while Postgres or the cache Redis is unreachable. General Redis down: DELETE answers 500 (the task cannot be queued; the same open question as ticket 15), and a task already running is dropped, which is harmless because only the counter is left and the next flush clears it. Accepted risks, each a window of milliseconds: a redirect that read the row just before the delete can cache it again, and a worker crash between the row and the cache key loses the task; either way the deleted Short Link keeps redirecting until its cache entry is evicted.

## Agent verifies
- Integration tests: create, warm the cache (redirect once), DELETE → 202, call `delete_link` directly → redirect 404, list no longer contains it, Click Count endpoint 404.
- Ownership tests with two Accounts.

## You verify
- As an Account, create a link and open it a few times.
- `DELETE` it in Swagger → 202.
- Within a few seconds: `curl -i <short_url>` → 404; `GET /api/v1/urls` no longer lists it.
- `docker compose exec redis-cache redis-cli KEYS *` → no cache key for that code; `docker compose exec redis redis-cli KEYS *` → no counter key. `psql` → row gone.
