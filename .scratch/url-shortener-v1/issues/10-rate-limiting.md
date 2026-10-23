# 10: Rate limiting

**What to build:** Every route is rate limited with a sliding window counter in the general Redis (the `limits` library, one atomic Lua script per check). The client is the Account when a valid access token is sent, otherwise the IP. The Visitor's IP comes from `X-Forwarded-For` only on a request that carries the proxy secret (ADR 0004). Limits come from `RateLimitConfig` in `app/core/config.py` (environment variables with the `RATELIMIT_` prefix); the limiter is `app/core/ratelimit.py`, the rules are `app/services/ratelimit.py`, and each route adds a dependency from `app/dependencies/ratelimit.py`. Defaults per minute: redirect 1000, shorten 10 anonymous / 30 Account, login 5 per IP and 10 per email, sign-up 3, everything else 60. Over the limit → 429 with `Retry-After`.

**Blocked by:** 05

**Status:** done

- [x] All routes (redirect, links, auth, health) go through the limiter
- [x] Per-group limits as in the spec, configurable via env
- [x] Anonymous keyed by IP; signed-in keyed by Account (two Accounts behind one IP have separate budgets)
- [x] Sign-up and login are always counted by IP, even with a token
- [x] Login is also limited per email typed into the form
- [x] Real client IP taken from `X-Forwarded-For` only when the request carries the proxy secret; a spoofed header without it is ignored
- [x] IPv6 counted per /64; an IPv4 address in IPv6 form counts as that IPv4 address
- [x] 429 response includes `Retry-After` (seconds, at least 1)
- [x] Sliding window: a burst at the window boundary can't get ~2x the limit
- [x] General Redis down or hung → requests go through (fail open) and a warning is logged
- [x] A limited request never reaches Postgres

## Agent verifies
- Integration tests with lowered limits (`backend/tests/test_ratelimit.py`): the limit passes, the next request is 429 with `Retry-After`; separate budgets per IP, per Account, per route group; login per IP and per email; sign-up; redirect; every route has a limiter; the client IP rules; the sliding window; fail open for a dead and a hung Redis.
- Time is moved by shortening the expiry of the counters in Redis, not with `time-machine` (the counters expire by Redis's clock).
- 24 hand breaks of the code, each caught by at least one test (listed in the ticket summary).

## You verify
- Local: all requests come from the Docker gateway IP, so they share one counter per group. That is enough for these steps.
- In Swagger, call `POST /api/v1/auth/login` with a wrong password 6 times → the 6th returns `429` with a `Retry-After` header (open the response headers in Swagger).
- In Swagger, call `POST /api/v1/urls` 11 times → first 10 are 201, then 429. Calling it with the Authorize token allows 30.
- Wait a minute → requests succeed again.
- Stop the general Redis (`docker compose stop redis`) → shortening still works (the API log shows a warning); start it again.

## Decisions (2026-10-23)

Researched before building: the Redis rate limiting guide, Cloudflare's rate limiting docs and its CGNAT study, Stripe's rate limiter post, Vercel's rewrite and header docs, OWASP's credential stuffing guide, and the source of the `limits` library.

- **A limit is per client, not total.** 10,000 requests per second from many Visitors all pass; one IP sending that much is limited. Total capacity is the cache Redis's job.
- **Library: `limits`** (framework first, `engineering.md`). It is the standard Python limiter, and its sliding window counter is an atomic Lua script. It reuses our general Redis connection pool, so it has the same 0.5 s timeout. Hand-written Lua would repeat it.
- **Sign-up gets its own limit, 3 per minute per IP** (Creator). In the original ticket it fell under "everything else" (60). One bot IP could then create 60 Accounts a minute, and each Account has its own 30 shortens a minute: 1,800 links a minute instead of 10.
- **Login is also limited per email, 10 per minute** (Creator). The login form always has an email, so this adds a second counter on that one route. 5 per IP does not slow a bot that uses many IPs on one Account. Cost: someone can lock one email's login for about a minute. The email is hashed in the key (fixed size, no emails in Redis).
- **Sign-up and login ignore the token.** A bot could sign up one Account and send its token on later sign-ups, so they count against that Account, which gives a fresh budget per Account.
- **Redirect is 1000 per minute, not 100.** Mobile carriers put hundreds to thousands of users behind one IP (Cloudflare's study), and a viral Short Link gets opened by a crowd. The limit exists to stop a script, not to ration clicks. A redirect is a cache hit, so a high number costs little. Decided by me because the Creator asked not to be asked; change `RATELIMIT_REDIRECT` if load tests show another number.
- **No composite keys such as IP + User-Agent.** A bot controls those fields for free and would send a new one on every request. The Account ID (a signed token) is the one extra key a client cannot fake, and shortening already has the escape "sign up".
- **The client IP uses a shared secret, not a list of proxy addresses.** The ticket said "trusted only from configured proxy addresses". Vercel's outgoing addresses are not fixed, and anyone can call the Render URL with a made-up header. Vercel's docs describe the replacement: Vercel adds a secret header to every rewrite, and the origin trusts the forwarded IP only when it matches. Needs ticket 13 (the header on the Vercel side). Locally no secret is set, so the connecting address is used.
- **Fail open** when the general Redis is down, the same as sign-in in ticket 15 and Stripe's advice. Cost: during a Redis outage there is no rate limiting.
- **Not covered:** a bot with thousands of IPs. Options for later: Cloudflare Turnstile on anonymous shorten, or Vercel Firewall rules.
- **Rate limit tests call the limiter through HTTP only.** The one exception is the `Retry-After` minimum of 1 second, tested with a stand-in limiter, because a real one cannot be made to report a reset time in the past on demand.
- **The proxy header must be checked on the live site** (ticket 13): this ticket reads the first address of `X-Forwarded-For`. Render sits behind its own proxy, so the first address might not be the Visitor's.

## Comments

- 2026-10-23: the Creator asked for research before planning ("rate limiting is a complex problem"), allowed changing the ticket, and decided sign-up 3 per minute and login per IP + per email.
