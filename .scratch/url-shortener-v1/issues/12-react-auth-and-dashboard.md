# 12: React auth + dashboard

**What to build:** Sign-up, login and logout pages, plus a dashboard for signed-in Accounts. The access token lives only in memory; the app silently calls refresh on load and when a request returns 401, so a user stays logged in across reloads for up to 7 days. The dashboard lists the Account's Short Links with Click Counts, lets them create new (non-expiring) Short Links, and delete one (with confirmation). The shorten page from 11 creates Account links when signed in.

**Blocked by:** 08, 11

**Status:** ready-for-human

- [x] Sign-up, login, logout pages with error messages (409, 401, 429)
- [x] Access token kept in memory only (not localStorage); refresh cookie handled by the browser
- [x] Reloading the page keeps you signed in (silent refresh); after logout, reload shows signed out
- [x] Refresh answering 503 (general Redis down, ticket 15) is treated as signed out: show login. Login then works, but sets no refresh cookie until Redis is back
- [x] Check here what ticket 15 left open: Swagger's Authorize box never calls refresh, so the refresh flow is first tested end to end in this ticket
- [x] Dashboard lists Short Links with short_url, destination_url, created_at, Click Count
- [x] Delete with confirmation → link disappears from the list
- [x] Shortening while signed in creates a link with no Expiry shown
- [x] Signed-out users visiting the dashboard are sent to login

## Agent verifies
- `npm run build` succeeds.
- Playwright run: sign up → dashboard empty → create link → open it 3 times → refresh dashboard → Click Count 3 → reload page → still signed in → delete → gone → logout → dashboard redirects to login. Check localStorage has no token. Report screenshots.

## You verify
- Do the same flow by hand in the browser.
- In devtools → Application: no token in localStorage; the refresh cookie is `HttpOnly`.
- Log in in one tab, log out, reload → you are logged out.

## Result (2026-10-24)
Built and checked by the agent (Vitest and Playwright, `frontend/e2e/account.spec.ts`, which follows the "Agent verifies" list
step by step). Left for the Creator: the "You verify" list above.

- Pages: `/login`, `/signup`, `/dashboard`; the header shows Log in and Sign up, or Dashboard, the email and Log out.
- Access token: one variable in memory (`src/auth/token.ts`). The refresh cookie is httpOnly (the test checks it).
- Silent refresh (`src/api.ts`, `src/auth/session.ts`): on page load, and once after a 401 with one retry. The refresh
  token rotates, so concurrent callers share one refresh. A refused refresh in the middle of use forgets the Account
  (`forget-account.ts`) and a page that needs one goes to Log in.
- A decision beyond the ticket, approved by the Creator on 2026-10-24: a plain flag `shorty.session` in localStorage (not a
  token) records that this browser signed in. Reason: the refresh cookie is httpOnly, so without the flag every page load of
  an anonymous visitor (most visitors) sends a refresh request that fails with a 401 (console noise and rate limit used).
  The ticket forbids the token in localStorage, not this flag.
- Refresh answering 503 is treated as signed out (tested with a faked 503; a real Redis outage was not produced).
- Sign-up checks the password rule (8 to 128 characters) on the page, because sign-up allows 3 requests a minute and a rejected
  request counts.
- Delete answers 202 and the server deletes in the background; the row is removed on the page at once and stays removed.
- The e2e tests make their own Accounts (emails `e2e-*`); `e2e/reset.ts` removes them and the limiter counters before and after a run.
- The Swagger Authorize box never calls refresh (ticket 15): the refresh flow is now tested end to end here.


## Creator's review (2026-10-24)
Tried sign-up and the dashboard by hand: works. Findings went to ticket 17 (icons with tooltips for Copy and Delete, the missing
email verification) and ticket 16 (the whole look is boring). This ticket stays `ready-for-human` until the Creator ticks the
"You verify" list and approves the commit.
