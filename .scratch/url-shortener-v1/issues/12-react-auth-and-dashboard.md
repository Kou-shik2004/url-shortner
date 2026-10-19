# 12: React auth + dashboard

**What to build:** Sign-up, login and logout pages, plus a dashboard for signed-in Accounts. The access token lives only in memory; the app silently calls refresh on load and when a request returns 401, so a user stays logged in across reloads for up to 7 days. The dashboard lists the Account's Short Links with Click Counts, lets them create new (non-expiring) Short Links, and delete one (with confirmation). The shorten page from 11 creates Account links when signed in.

**Blocked by:** 08, 11

**Status:** ready-for-agent

- [ ] Sign-up, login, logout pages with error messages (409, 401, 429)
- [ ] Access token kept in memory only (not localStorage); refresh cookie handled by the browser
- [ ] Reloading the page keeps you signed in (silent refresh); after logout, reload shows signed out
- [ ] Refresh answering 503 (general Redis down, ticket 15) is treated as signed out: show login. Login then works, but sets no refresh cookie until Redis is back
- [ ] Check here what ticket 15 left open: Swagger's Authorize box never calls refresh, so the refresh flow is first tested end to end in this ticket
- [ ] Dashboard lists Short Links with short_url, destination_url, created_at, Click Count
- [ ] Delete with confirmation → link disappears from the list
- [ ] Shortening while signed in creates a link with no Expiry shown
- [ ] Signed-out users visiting the dashboard are sent to login

## Agent verifies
- `npm run build` succeeds.
- Playwright run: sign up → dashboard empty → create link → open it 3 times → refresh dashboard → Click Count 3 → reload page → still signed in → delete → gone → logout → dashboard redirects to login. Check localStorage has no token. Report screenshots.

## You verify
- Do the same flow by hand in the browser.
- In devtools → Application: no token in localStorage; the refresh cookie is `HttpOnly`.
- Log in in one tab, log out, reload → you are logged out.
