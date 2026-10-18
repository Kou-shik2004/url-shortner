# 08: Delete Short Link

**What to build:** An Account deletes one of its Short Links. The API returns 202 Accepted immediately and queues a `delete_link` Celery task that removes the database row, the redirect cache entry and the pending Click counter. After the task runs, the Short Link returns 404. Until then it may still redirect (an accepted trade-off). Deleting someone else's or an unknown Short Link returns 404.

**Blocked by:** 07

**Status:** ready-for-agent

- [ ] `DELETE /api/v1/urls/{code}` → 202 for own link; 404 for another Account's, anonymous, or unknown; 401 without a token
- [ ] `delete_link` task (in `app/tasks/links.py`) removes the row, cache key and counter key
- [ ] After the task: redirect → 404; the link is gone from `GET /api/v1/urls`
- [ ] Deleting the same link twice is safe (second call 404, task is idempotent)

## Agent verifies
- Integration tests: create, warm the cache (redirect once), DELETE → 202, call `delete_link` directly → redirect 404, list no longer contains it, Click Count endpoint 404.
- Ownership tests with two Accounts.

## You verify
- As an Account, create a link and open it a few times.
- `DELETE` it in Swagger → 202.
- Within a few seconds: `curl -i <short_url>` → 404; `GET /api/v1/urls` no longer lists it.
- `docker compose exec redis-cache redis-cli KEYS *` → no cache key for that code; `docker compose exec redis redis-cli KEYS *` → no counter key. `psql` → row gone.
