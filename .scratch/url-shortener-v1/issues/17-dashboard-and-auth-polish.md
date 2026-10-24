# 17: Dashboard and auth polish, and a known security flaw

**Status:** ready-for-human (built and checked by the agent; the sign-up flaw still needs a spec decision, not built)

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
- The backend's FastAPI title was "URL Shortener" (Swagger, `openapi.json`); renamed to Shorty (see Result).
- A real general-Redis outage was never produced for the refresh 503 case (tested with a faked 503; the testing rules allow it).
- The dashboard layout (heading left, shorten card right, table below) was called lopsided by the design critic; revisit it
  together with ticket 16's direction.

## Verify
Vitest for the icon buttons (names, tooltip on focus, copied and failed states), Playwright for hover and keyboard, a
separate critic agent, and the Creator looking at the running dashboard.

## Result (2026-10-24)
Built and checked by the agent. Left for the Creator: look at the running dashboard and approve the commit.
The Creator said (2026-10-24) the current look is enough and the small leftovers are mine to decide, so there was no
redesign and no layout rework.

Done:
- Copy and Delete are icon buttons (`links-list.tsx`, shadcn `tooltip` added with a dry run first; nothing else was
  overwritten). The word shows on hover and on keyboard focus. The accessible name keeps the form "<word> <short url>": "Copy ...", and after a copy "Copied ..." or "Could not copy ...",
  as the button text did before.
  Copied shows a check icon and the tooltip "Copied"; a refused copy shows a warning icon and "Could not copy".
  Decision with a reason: the Copy tooltip has `closeOnClick={false}`, because by default a click closes the tooltip, so
  "Copied" would never be seen (a test caught it). Delete keeps the default: it opens a dialog.
- Short URL in the table has no `http://` or `https://` (`withoutScheme`, `lib/format.ts`). The link target, the copied
  text and the accessible names keep the full URL. Production still needs checking after ticket 13.
- Page title per route (`strings.titles`, `head` on each route, `HeadContent` in the root route).
- After a failed Log in / Sign up submit, focus goes to the first field with a message (also for a server 409 or 422 on a
  field). An alert with no field (wrong password, 429, network) leaves focus where it is.
- The loading placeholder has the shape of the table: a header row and three rows.
- The API title is "Shorty" (`backend/app/main.py`); the generated client did not change.

Not done, with reasons:
- Header Log in / Sign up appearing late: a returning signed-in visitor's state is unknown until the refresh answers, so
  showing either set earlier would show the wrong one for some visitors. Anonymous visitors already get an instant answer.
- Dashboard layout and restyle: the Creator said the current page is enough.
- A real general-Redis outage for the refresh 503: the faked 503 is allowed by `testing.md`.
- Email verification at sign-up: still a spec change (ADR first), waiting for the Creator.

Changed expected values in existing tests: the Short URL link text in `links-list.test.tsx` no longer has the scheme
(the intended change). Nothing else.

Breaks tried by hand, each turned a test red: the copy tooltip closing on click; Delete icon without its accessible name;
scheme cut from the link target; scheme cut from the copied text; a skeleton with two rows; the copy tooltip never saying
Copied; the Delete tooltip word changed; focus order swapped; no focus after a server field error; a missing title on one
route. One break was first missed (a regex without `^`): the test words started with a scheme, so the break changed nothing
there. A test with a scheme in the middle was added and the break is now caught.
Reviewed by two separate agents (standards and spec): no serious defect. Fixed after the review: the three copy icons were not
asserted (a test now needs three different icons), and a server 422 on a field had no focus test. Known and left: the
skeleton shows 3 columns, not 5, and its widths are plain look choices; the clipboard stand-in in two tests is not restored
(it is the habit of the file and no test follows it).
Not tested: touch screens for the tooltip (no hover there; the accessible name and the confirm dialog carry the meaning).
Wrong assumption of mine, found by a failing test: Base UI's tooltip popup has no `tooltip` role, so tests find it by its
`data-slot`.
