# 09: Daily expired cleanup

**What to build:** A daily Celery beat task deletes every Short Link whose Expiry has passed, together with its redirect cache entry and Click counter, so the database doesn't grow forever. Account Short Links (no Expiry) are never touched.

**Blocked by:** 07

**Status:** ready-for-agent

- [ ] `delete_expired_links` (in `app/tasks/links.py`) scheduled daily by beat
- [ ] Deletes only links with `expires_at` in the past; leaves unexpired and Account links
- [ ] Removes their cache keys (cache Redis) and counter keys (general Redis)
- [ ] After cleanup, an expired Short Link returns 404 (before cleanup it was 410)
- [ ] Safe to run repeatedly and on an empty table

## Agent verifies
- Integration test with `time-machine`: create an anonymous link, an Account link, and a fresh anonymous link; move 11 days; expired link → 410; call `delete_expired_links` directly → expired link 404, the other two unchanged.

## You verify
- Create an anonymous link; in `psql` set its `expires_at` to yesterday; `curl -i` → 410.
- Trigger the task by hand (documented command, e.g. via `celery call` or a Python one-liner in the worker container).
- `curl -i` again → 404; `psql` → row gone; your Account links still work.
- `docker compose logs beat` shows the task on its daily schedule.
