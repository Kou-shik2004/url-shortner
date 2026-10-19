# 09: Daily expired cleanup

**What to build:** A daily Celery beat task deletes every Short Link whose Expiry has passed, together with its redirect cache entry and Click counter, so the database doesn't grow forever. Account Short Links (no Expiry) are never touched.

**Blocked by:** 07

**Status:** done

- [x] `delete_expired_links` (in `app/tasks/links.py`) scheduled daily by beat
- [x] Deletes only links with `expires_at` in the past; leaves unexpired and Account links
- [x] Removes their cache keys (cache Redis) and counter keys (general Redis)
- [x] After cleanup, an expired Short Link returns 404 (before cleanup it was 410)
- [x] Safe to run repeatedly and on an empty table
- [x] Decided during this ticket (spec "Background tasks"): a Short Link is expired when Python's clock is at or past its Expiry, the same check as the redirect's 410, so it is deleted from the exact moment the redirect calls it expired. Beat runs the task daily at 00:00 UTC with a `crontab`, not `timedelta(days=1)`: an interval's first run is one interval after beat starts, so a beat restarted more often than daily would never run it. The task deletes the rows first, then the cache keys, then the counter keys, and is not retried: an expired Short Link already answers 410, so a failed run harms nothing and the next day's run deletes it. If a Redis fails after the rows are gone, what is left is harmless: the cache entry's TTL already ended at the Expiry, and the next flush takes a leftover counter. The task returns how many Short Links it deleted, shown in the worker log.

## Agent verifies
- Integration test with `time-machine`: create an anonymous link, an Account link, and a fresh anonymous link (its Expiry written into Postgres past the time travel, because Postgres `now()` ignores `time-machine`); move 11 days; expired link → 410; call `delete_expired_links` directly → expired link 404, the other two unchanged.

## You verify
- Create an anonymous link; in `psql` set its `expires_at` to yesterday; `curl -i` → 410.
- Trigger the task by hand: `docker compose exec worker celery -A app.core.celery_app call app.tasks.links.delete_expired_links`. `docker compose logs worker` shows `Task app.tasks.links.delete_expired_links[...] succeeded in ...: N`, where N is how many expired Short Links it deleted (every expired one in your database, not only the new one).
- `curl -i` again → 404; `psql` → row gone; your Account links still work.
- `docker compose logs beat` shows the task on its daily schedule (sent at 00:00 UTC).
