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

**Status:** needs-triage

Behavior to settle and build (proposed, from the Creator's words):

- [ ] Login with a correct email and password while the general Redis is down → 200 with an
      access token. No refresh cookie is set, because there is nowhere to store it.
- [ ] Signup while the general Redis is down → 201 with an access token and no refresh cookie
      (the Account row is already committed, so the signup must not fail after it).
- [ ] Refresh while the general Redis is down → a clear error instead of a 500 (status to decide:
      401 sign in again, or 503 try later), so the frontend knows what to do.
- [ ] Logout while the general Redis is down → still 204 and the cookie is cleared; the stored
      refresh token cannot be deleted, and it expires on its own (7 days).
- [ ] A token check (`CurrentAccountDep`) never needs Redis, so signed-in requests keep working.
- [ ] Spec, ADR 0003 (JWT with rotating refresh tokens) and the failure matrix in
      `.scratch/url-shortener-v1/spec.md` updated.

## Open questions for triage

- Is a refresh token stored "later" ever needed, or is "no refresh cookie" enough?
- Refresh with Redis down: 401 or 503?

## Comments

- 2026-10-19 (ticket 07): the Creator asked whether this is a bug. Yes. Ticket 05 never planned for
  a failure of the general Redis. The 500 is an unhandled error, not a decision.
