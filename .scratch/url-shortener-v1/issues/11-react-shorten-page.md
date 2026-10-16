# 11: React shorten page

**What to build:** A React + Vite frontend with one page where anyone pastes a Destination URL and gets a Short Link back, with a copy button and (for anonymous links) the Expiry shown. Validation errors and 429s from the API are shown as readable messages. In development, the Vite dev server proxies `/api` and Short Code paths to the API, mirroring the production Vercel rewrites (ADR 0004).

**Blocked by:** 02

**Status:** ready-for-agent

- [ ] Vite + React app added to the repo (and runnable alongside Compose)
- [ ] Form → `POST /api/v1/urls` → shows the Short Link, a copy button, and the Expiry date
- [ ] Error states: invalid URL (422) and rate limited (429) show friendly messages
- [ ] Dev proxy forwards `/api/*` and `/{code}` (to `/api/v1/urls/{code}`) to the backend, so the page uses relative URLs only
- [ ] The production build (`npm run build`) succeeds
- [ ] `.github/workflows/frontend.yml` (same triggers as `backend.yml`, paths `frontend/**` and `.github/workflows/**`) runs ESLint, `tsc` and `npm run build`

## Agent verifies
- `npm run build` succeeds with no type/lint errors.
- Use the browser tool (Playwright) to load the page, submit a URL, confirm a Short Link appears, open it, and confirm it redirects; submit `javascript:alert(1)` and confirm an error message shows. Report screenshots.

## You verify
- Start the backend and the Vite dev server; open the page.
- Shorten a URL → a Short Link and an expiry date appear. Click "copy", paste in a new tab → it redirects.
- Enter `not a url` → a readable error appears, the page doesn't crash.
