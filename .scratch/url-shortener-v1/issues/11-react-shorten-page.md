# 11: React shorten page

**What to build:** A React + Vite frontend with one page where anyone pastes a Destination URL and gets a Short Link back, with a copy button and (for anonymous links) the Expiry shown. Validation errors and 429s from the API are shown as readable messages. In development, the Vite dev server proxies `/api` and Short Code paths to the API, mirroring the production Vercel rewrites (ADR 0004).

**Blocked by:** 02

**Status:** done

- [x] Vite + React app added to the repo (and runnable alongside Compose)
- [x] Form → `POST /api/v1/urls` → shows the Short Link, a copy button, and the Expiry date
- [x] Error states: invalid URL (422) and rate limited (429) show friendly messages
- [x] Dev proxy forwards `/api/*` and `/{code}` (to `/api/v1/urls/{code}`) to the backend, so the page uses relative URLs only
- [x] The production build (`npm run build`) succeeds
- [x] `.github/workflows/frontend.yml` (same triggers as `backend.yml`, paths `frontend/**` and `.github/workflows/**`) runs ESLint, `tsc` and `npm run build`

## Agent verifies
- `npm run build` succeeds with no type/lint errors.
- Use the browser tool (Playwright) to load the page, submit a URL, confirm a Short Link appears, open it, and confirm it redirects; submit `javascript:alert(1)` and confirm an error message shows. Report screenshots.

## You verify
- Start the backend and the Vite dev server; open the page.
- Shorten a URL → a Short Link and an expiry date appear. Click "copy", paste in a new tab → it redirects.
- Enter `not a url` → a readable error appears, the page doesn't crash.

## Result (2026-10-24)
- Stack as in `docs/project-structure.md` (TanStack Router and Query, Hey API client, shadcn on Base UI).
  The Creator picked the "Night console" look and the tinyurl.com layout; see `DESIGN.md`.
- Wording on the page: "Long URL", "Short URL", "Visit URL", "Copy", "Shorten another URL" (`CONTEXT.md`, "UI wording").
- The ticket's "relative URLs only" needed `src/hey-api.ts`: the generated client had `http://localhost:8000` built in.
- Tests: Vitest (error mapping, Expiry format, copy timing, page behaviour) and Playwright (`frontend/e2e`, real browser,
  real API). Not in the ticket; added because `testing.md` applies to frontend tickets.
- Also added: a component index at `/dev/components` (every component in every state; development only, a production
  build answers 404), approved by the Creator once and used as the visual reference.
- Left out on purpose: Log in / Sign up links (ticket 12), a recent-links list, QR code, Share button.
