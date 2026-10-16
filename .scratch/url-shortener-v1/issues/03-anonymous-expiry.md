# 03: Anonymous Expiry

**What to build:** Every Short Link created without an Account gets an Expiry 10 days after creation. Opening a Short Link after its Expiry returns 410 Gone (not 404), at the exact moment of Expiry, regardless of whether any cleanup has run.

**Blocked by:** 02

**Status:** ready-for-agent

- [ ] `expires_at` column added by migration
- [ ] Anonymous `POST /api/v1/urls` response has `expires_at` = created_at + 10 days
- [ ] Redirect just before Expiry → 302; at/after Expiry → 410
- [ ] Unknown Short Code is still 404 (410 only for links that existed)

## Agent verifies
- Integration tests using `time-machine`: create a link, move to 9 days 23:59 → 302; move to 10 days → 410.
- Test that unknown codes still return 404.

## You verify
- Create a Short Link in Swagger and check `expires_at` is 10 days out.
- In the database (`docker compose exec postgres psql …`), set that link's `expires_at` to a past time.
- `curl -i <short_url>` → `410 Gone`.
