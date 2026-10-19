# JWT auth with rotating refresh tokens tracked in Redis

Accounts authenticate with a 15-minute access JWT (held in React memory, sent as a Bearer header) and a 7-day refresh token in an httpOnly cookie. Refresh tokens are rotated on every use, and their IDs are stored in Redis, so logging out (or reusing a stolen, already-rotated token) actually invalidates them. JWT was chosen over Redis server sessions because it is the common industry pattern, even though one server would make sessions simpler.

## Considered Options

- Redis server sessions: simpler, and logout is instant, but rejected in favour of the more common JWT pattern.
- A single long-lived JWT in localStorage: rejected because an XSS bug could steal it and logout could not invalidate it.

## Consequences

- Refresh tokens depend on the general Redis, but sign-in does not (ticket 15). While it is down, login and sign-up return an access token with no refresh cookie, refresh answers 503, and logout clears the cookie but cannot revoke the stored token, which ends with its 7-day TTL.
