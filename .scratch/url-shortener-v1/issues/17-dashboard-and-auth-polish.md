# 17: Dashboard and auth polish, and a known security flaw

**Status:** ready-for-agent (the flaw at the end needs a spec decision first)

**Blocked by:** 12 (built, uncommitted)

**What to build:** Small fixes the Creator and the reviews found in ticket 12's pages.

## From the Creator (2026-10-24)
- **Copy and Delete should be icons** with the words on hover: "Copy and Delete could be icons ... If we hover over them we
  get the Copy and Delete text. That will be a better UI." (screenshot: `.notes/reference/shorty-dashboard-row-screenshot.png`)
  - Icon buttons in the table row (Phosphor icons, already installed), a tooltip with the word on hover **and** on keyboard
    focus, the accessible name stays ("Copy <short url>", "Delete <short url>"), the copied state shows a check icon and the
    tooltip says "Copied", a refused clipboard write says "Could not copy". Add the shadcn `tooltip` component
    (`npx shadcn@latest add tooltip` with `--dry-run` and `--diff` first, see the handoff warning).
  - Touch devices have no hover: the accessible name and the confirmation dialog still make the action clear.
- "Make the website's components much better": the Creator finds the whole UI boring. The redesign is ticket 16; apply the
  chosen direction to the auth pages and the dashboard too (same tokens, same interactivity level).

## Known flaw, found by the Creator (needs a decision, not for now)
- **Sign-up does not check that the email exists.** "Without even checking that, we are giving them access to store their
  URLs. Many people can misuse this ... we can fix this later, but understand this could be a flaw." (screenshot of the sign-up
  page: `.notes/reference/shorty-signup-screenshot.png`)
- `spec.md` lists "Email verification, password reset, OAuth/social login" as **out of scope**, so this is a spec change:
  write an ADR first (a verification email with a one-time token, who sends the mail, expiry, resend limits, what an
  unverified Account may do), then a backend ticket, then the frontend (a "check your email" page). Password reset needs the
  same mail path. Do not build before the Creator decides.

## Left over from the reviews of ticket 12 (small, optional)
- After a failed submit on Log in / Sign up, move focus to the first invalid field.
- A page title per route ("Log in - Shorty", "Dashboard - Shorty"); now every route has the same title.
- The dashboard loading skeleton is three plain bars; shape it like the table (header row and rows).
- The header's Log in / Sign up appear a moment after load (layout shift while the session is being asked).
- The dashboard Short URL column prints the full URL; in dev it is `http://localhost:8000/api/v1/urls/<code>` (the spec's
  setting). Check what production returns (ticket 13) and show it without the scheme if it is long.
- The backend's FastAPI title is still "URL Shortener" (Swagger, `openapi.json`); rename to Shorty and regenerate the client.
- A real general-Redis outage was never produced for the refresh 503 case (tested with a faked 503; the testing rules allow it).
- The dashboard layout (heading left, shorten card right, table below) was called lopsided by the design critic; revisit it
  together with ticket 16's direction.

## Verify
Vitest for the icon buttons (names, tooltip on focus, copied and failed states), Playwright for hover and keyboard, a
separate critic agent, and the Creator looking at the running dashboard.
