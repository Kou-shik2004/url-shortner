# 07: Click counting

**What to build:** Every successful redirect increments a per-Short-Code Click counter in Redis (the redirect still never writes to Postgres). A Celery beat task runs every 60 seconds and moves pending counts into Postgres. It takes and resets each counter atomically (e.g. `GETDEL`) so Clicks arriving mid-flush are not lost. The Click Count shown in list/detail = Postgres value + pending Redis value, so it is always current. See ADR 0001.

**Blocked by:** 04, 06

**Status:** done

- [x] Each 302 redirect increments the counter; 404/410 do not
- [x] Redirect path performs no Postgres writes
- [x] `flush_click_counts` task (in `app/tasks/clicks.py`) scheduled every 60s by beat; Celery tasks use sync access, so this ticket adds psycopg v3 back to the dependencies
- [x] Flush is atomic per counter; Clicks during a flush are counted in the next flush, never lost or double-counted
- [x] List/detail Click Count = flushed + pending, identical before and after a flush
- [x] Failures (decided during this ticket, spec "Click counter"): general Redis down → redirect still 302 (Click lost; a hung Redis may still count it later), list/stats 503; Postgres down during a flush → counts put back, retried by the next scheduled flush; both Redis clients time out after 0.5 s so a hung Redis takes the same fallback

## Agent verifies
- Integration tests: 5 redirects → Click Count 5 (before flush); call `flush_click_counts` directly → still 5; 3 more redirects → 8; flush → 8.
- Test that 404/410 responses don't change the count.
- A test that increments between "take" and "write" in the flush (or proves atomicity via `GETDEL`) and asserts no loss.

## You verify
- Create a Short Link as an Account. Open its Short Link 5 times in a browser tab (Swagger cannot follow the 302 to another site).
- `GET /api/v1/urls/{code}/stats` → `click_count: 5` immediately.
- `docker compose exec redis redis-cli GET clicks:<code>` → 5. Wait ~60s (watch `docker compose logs beat worker` for the flush) → Redis key gone, `psql` shows `click_count = 5`, and the API still says 5.
- Failure drill (start each service again before the next step):
  - `docker compose stop redis-cache` → the redirect still answers 302 and the count still grows.
  - `docker compose stop redis` → the redirect still answers 302; stats answer 503 `Click Counts are unavailable right now`.
  - Open the link a few times, then `docker compose stop postgres` → the worker log shows the flush failing, and `redis-cli GET clicks:<code>` still holds the count. `docker compose start postgres` → after the next flush, `psql` has the full count.
  - `docker compose stop worker beat`, then open the link → stats still go up; start them → the next flush writes the count.
  - `docker compose pause redis-cache` → the Short Link still opens in a browser tab in under a second; `docker compose unpause redis-cache`.
