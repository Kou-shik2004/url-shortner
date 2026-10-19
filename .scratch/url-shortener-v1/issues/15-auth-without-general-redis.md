# 15: Sign-in keeps working when the general Redis is down

**What to build:** Today the auth routes assume the general Redis is always up. When it is down,
login and signup answer a bare 500, because they cannot store the refresh token, and refresh and
logout answer 500 too. Found during ticket 07's manual test (2026-10-19, API log:
`redis.exceptions.ConnectionError` on `POST /api/v1/auth/login`).

The Creator's position: a down general Redis must cost only the refresh token, never sign-in.
The refresh token exists so that an Account is not signed out when the access token expires; it
is not a reason to refuse a correct email and password. A missing refresh token should only mean
the Account is signed out again when the access token expires, as if there were no refresh.

**Blocked by:** 05

**Status:** done

Behavior to settle and build (proposed, from the Creator's words):

- [x] Login with a correct email and password while the general Redis is down → 200 with an
      access token. No refresh cookie is set, because there is nowhere to store it.
- [x] Signup while the general Redis is down → 201 with an access token and no refresh cookie
      (the Account row is already committed, so the signup must not fail after it).
- [x] Refresh while the general Redis is down → a clear error instead of a 500 (503, decided below), so the frontend knows what to do.
- [x] Logout while the general Redis is down → still 204 and the cookie is cleared; the stored
      refresh token cannot be deleted, and it expires on its own (7 days).
- [x] A token check (`CurrentAccountDep`) never needs Redis, so signed-in requests keep working.
- [x] Spec, ADR 0003 (JWT with rotating refresh tokens) and the failure matrix in
      `.scratch/url-shortener-v1/spec.md` updated.

## Decisions (2026-10-20)

- Refresh with the general Redis down: **503** `Refresh is unavailable right now` (Creator). The
  cookie is still valid and works again once Redis is back, so 401 ("invalid token") would be
  false. Ticket 12's frontend treats it as signed out.
- A refresh token is never stored "later": no cookie is enough, as the Creator's position says.
- Redis failing after the refresh's `GETDEL`: 200 with an access token and no new cookie, the
  same rule as login (the old token is already spent).
- Logout cannot revoke the token while Redis is down; the cookie is cleared and the stored `jti`
  ends with its 7-day TTL. Accepted for an outage only.
- Out of scope: Swagger's Authorize box never calls refresh, so the refresh flow is tested end to
  end with the frontend (ticket 12).

## Comments

- 2026-10-19 (ticket 07): the Creator asked whether this is a bug. Yes. Ticket 05 never planned for
  a failure of the general Redis. The 500 is an unhandled error, not a decision.
