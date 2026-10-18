# 10: Rate limiting

**What to build:** Every endpoint is rate limited with a sliding window counter in Redis. The client key is the Account ID when a valid access token is present, otherwise the client IP, read from `X-Forwarded-For` and trusted only from configured proxy addresses (Uvicorn proxy headers). Limits come from a settings class in `app/core/config.py` (environment variables with the `RATELIMIT_` prefix); the limiter lives in `app/services/ratelimit.py` and is applied as a dependency (`app/dependencies/ratelimit.py`). Defaults per minute: redirect 100, shorten 10 anonymous / 30 Account, login 5, everything else 60. Over the limit → 429 with `Retry-After`. See ADR 0004 for why the forwarded IP matters.

**Blocked by:** 05

**Status:** ready-for-agent

- [ ] All routes (redirect, links, auth, health) go through the limiter
- [ ] Per-group limits as above, configurable via env
- [ ] Anonymous keyed by IP; signed-in keyed by Account (two Accounts behind one IP have separate budgets)
- [ ] Real client IP taken from `X-Forwarded-For` only when the request comes from a trusted proxy; spoofed header from an untrusted source is ignored
- [ ] 429 response includes `Retry-After` (seconds)
- [ ] Sliding window: a burst at the window boundary can't get ~2x the limit

## Agent verifies
- Integration tests with lowered limits (e.g. 3/min): 3 OK then 429 with `Retry-After`; different IPs (via trusted forwarded header) have separate budgets; two Accounts from one IP have separate budgets; login limit is independent of shorten.
- `time-machine` test: after the window passes, requests succeed again; boundary burst stays within the sliding limit.

## You verify
- Set the login limit low in `.env` (or use the default 5) and restart the api.
- Run a loop of 6 bad logins with curl → the 6th returns `429` with a `Retry-After` header.
- Run `for i in $(seq 1 15); do curl -s -o /dev/null -w "%{http_code}\n" -X POST …/api/v1/urls -d …; done` → first 10 are 201, then 429.
- Wait a minute → requests succeed again.
