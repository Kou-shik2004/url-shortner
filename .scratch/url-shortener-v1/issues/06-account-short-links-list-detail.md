# 06: Account Short Links + list/detail

**What to build:** A signed-in Creator creates Short Links that belong to their Account and never expire. They can list all their Short Links and view one, each showing the Click Count (from Postgres only for now; always 0 until 07). Short Links belonging to another Account, or anonymous ones, are reported as 404 so their existence isn't revealed.

**Blocked by:** 02, 05

**Status:** done

- [x] `account_id` (nullable FK to `account`, `ON DELETE RESTRICT`) and `click_count` (default 0) columns on `link` via migration, with an index on `(account_id, created_at)` for the list
- [x] Ownership is a dependency chained on the `short_code` path variable (`fastapi.md`, Chain dependencies); another Account's link raises the links not-found error (`app/exceptions/links.py`)
- [x] `POST /api/v1/urls` with a valid Bearer token → Short Link owned by the Account, `expires_at` null
- [x] Same request without a token still creates an anonymous, expiring link (02/03 unchanged); a token that is sent but rejected is 401, never anonymous (Creator, 2026-10-19)
- [x] `GET /api/v1/urls` → only the caller's Short Links, newest first, with short_code, short_url, destination_url, created_at, click_count
- [x] `GET /api/v1/urls/{code}/stats` → 200 for own link; 404 for another Account's link, an anonymous link, or an unknown code
- [x] Both endpoints → 401 without a valid token

## Agent verifies
- Integration tests with two Accounts (A and B) and one anonymous link: A sees only A's links; A gets 404 on B's and the anonymous link.
- `time-machine`: an Account link still redirects after 30 days.

## You verify
- In Swagger, sign up as two different emails (use two browser windows or swap the Authorize token).
- As A, create two links; as B, create one. `GET /api/v1/urls` as A shows only A's two.
- As A, `GET /api/v1/urls/<B's code>/stats` → 404.
- Check that A's link has `expires_at: null`.
