# 02: Anonymous shorten + redirect

**What to build:** An anonymous Creator posts a Destination URL and gets back a Short Link with a 7-character Short Code. A Visitor who opens the Short Link (`GET /api/v1/urls/{short_code}`; the public domain maps `/{short_code}` to it, ADR 0004) gets a 302 to the Destination URL; an unknown Short Code gives 404. Short Code = SHA-256 of (Destination URL + next Postgres sequence value), Base62-encoded bytes, 7 characters; on a unique conflict, retry with the next sequence value (bounded). URL validation rejects non-http(s) schemes, a missing host, our own public domain, and anything over 2048 characters. The redirect reads from Postgres directly (cache comes in 04). See ADR 0002.

**Blocked by:** 01

**Status:** done

- [x] `link` table + Short Code sequence created by migration (the table was `links` until migration 0005 made table names singular)
- [x] `POST /api/v1/urls {url}` → 201 with short_code, short_url (public base URL + code), destination_url, created_at, expires_at (null for now)
- [x] Same Destination URL shortened twice → two different Short Codes
- [x] Short Codes are exactly 7 chars from `0-9a-zA-Z`
- [x] 422 for: `javascript:`/`data:`/`file:`/`ftp:` schemes, no host, own domain, >2048 chars, empty/malformed
- [x] Collision → retry succeeds with a different code; repeated failure → clear 5xx, never a duplicate
- [x] `GET /api/v1/urls/{short_code}` → 302 with `Location` = Destination URL; unknown → 404

## Agent verifies
- Integration tests (HTTP seam) for every criterion above, including a forced collision (pre-insert the code the next sequence value would produce; the generator is not patched) that still returns 201 with a different code.
- Unit tests for the Short Code generator: deterministic for the same input, 7 chars, valid alphabet.

## You verify
- In Swagger, `POST /api/v1/urls` with `https://example.com/some/long/path` → copy `short_url`.
- `curl -i <short_url>` → `HTTP/1.1 302` and `location: https://example.com/some/long/path`.
- Open the Short Link in a browser → lands on example.com.
- Shorten the same URL again → different Short Code.
- Try `javascript:alert(1)` and `http://localhost:<port>/abc` (own domain) → both 422 with a readable message.
- `curl -i http://localhost:<port>/api/v1/urls/zzzzzzz` → 404.
