# 07: Click counting

**What to build:** Every successful redirect increments a per-Short-Code Click counter in Redis (the redirect still never writes to Postgres). A Celery beat task runs every 60 seconds and moves pending counts into Postgres. It takes and resets each counter atomically (e.g. `GETDEL`) so Clicks arriving mid-flush are not lost. The Click Count shown in list/detail = Postgres value + pending Redis value, so it is always current. See ADR 0001.

**Blocked by:** 04, 06

**Status:** ready-for-agent

- [ ] Each 302 redirect increments the counter; 404/410 do not
- [ ] Redirect path performs no Postgres writes
- [ ] `flush_click_counts` task (in `app/tasks/clicks.py`) scheduled every 60s by beat; Celery tasks use sync access, so this ticket adds psycopg v3 back to the dependencies
- [ ] Flush is atomic per counter; Clicks during a flush are counted in the next flush, never lost or double-counted
- [ ] List/detail Click Count = flushed + pending, identical before and after a flush

## Agent verifies
- Integration tests: 5 redirects → Click Count 5 (before flush); call `flush_click_counts` directly → still 5; 3 more redirects → 8; flush → 8.
- Test that 404/410 responses don't change the count.
- A test that increments between "take" and "write" in the flush (or proves atomicity via `GETDEL`) and asserts no loss.

## You verify
- Create a Short Link as an Account. Open it 5 times with `curl -s -o /dev/null <short_url>`.
- `GET /api/v1/urls/{code}/stats` → `click_count: 5` immediately.
- `docker compose exec redis redis-cli GET <counter key>` → 5. Wait ~60s (watch `docker compose logs beat worker` for the flush) → Redis key gone, `psql` shows `click_count = 5`, and the API still says 5.
