# 05: Accounts + JWT auth

**What to build:** A Creator can sign up and log in with email + password and get an Account. Login returns a 15-minute access JWT in the body and sets a 7-day refresh JWT (with a unique `jti`) in an httpOnly, Secure, SameSite=Lax cookie scoped to the auth path. The refresh token's `jti` is stored in Redis. Refresh rotates the token (old `jti` deleted, new one issued); a token whose `jti` isn't in Redis is rejected. Logout deletes the `jti` and clears the cookie. `GET /api/v1/auth/me` returns the signed-in Account. Passwords are hashed with argon2 or bcrypt. See ADR 0003.

**Blocked by:** 01

**Status:** ready-for-agent

- [ ] `accounts` table (email unique, stored lowercase) via migration
- [ ] `POST /api/v1/auth/signup` → 201 + access token + refresh cookie; duplicate email (any case) → 409; weak/invalid input → 422
- [ ] `POST /api/v1/auth/login` → 200 + tokens; wrong password or unknown email → 401 with the same message
- [ ] `GET /api/v1/auth/me` with a valid Bearer token → 200 `{email, created_at}`; missing/invalid/expired → 401
- [ ] `POST /api/v1/auth/refresh` → new access token + rotated cookie; reusing the old refresh token → 401
- [ ] `POST /api/v1/auth/logout` → 204; that refresh token no longer works
- [ ] Password is never stored or logged in plain text

## Agent verifies
- Integration tests for every criterion, including: access token rejected after 15 min and refresh rejected after 7 days (`time-machine`); rotation reuse rejected; logout invalidates.
- Test that the stored password column is not equal to the plain password.

## You verify
- In Swagger: sign up, copy the access token, click "Authorize", call `/api/v1/auth/me` → your email.
- In browser devtools → Application → Cookies: the refresh cookie is `HttpOnly`.
- `docker compose exec redis redis-cli KEYS *` → one refresh-token key. Call refresh → old key gone, new key present.
- Call logout → key gone; calling refresh again → 401.
- `psql`: the `accounts.password_hash` is a long hash, not your password.
