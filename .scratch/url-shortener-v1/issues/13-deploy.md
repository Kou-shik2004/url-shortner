# 13: Deploy

**What to build:** The app runs on a public URL. The backend (FastAPI, Celery worker, Celery beat, Postgres, general Redis and cache Redis, ADR 0005) runs on Render, and the React app on Vercel. Vercel rewrites forward `/api/*` to Render, and `/:short_code` to `/api/v1/urls/:short_code`, so Short Links, the API and the dashboard share one domain and the refresh cookie is first-party. Uvicorn trusts `X-Forwarded-For` only from Vercel, so rate limiting sees real Visitor IPs. The public base URL is set to the Vercel domain. See ADR 0004.

**Blocked by:** 09, 10, 12

**Status:** ready-for-agent

- [ ] Render services: web (api, runs migrations on deploy), worker, beat, Postgres, two Key Value instances (general `noeviction`, cache `allkeys-lfu`)
- [ ] Vercel project with rewrites for `/api/*` and `/:short_code` → `/api/v1/urls/:short_code`; SPA routes still work
- [ ] Env vars set on both platforms (secrets not committed): on Render `ENVIRONMENT=production`, `DATABASE_URL`, `REDIS_URL`, `AUTH_JWT_SECRET`, `LINKS_PUBLIC_BASE_URL`, `LINKS_CACHE_REDIS_URL` (and the `RATELIMIT_` values if changed); deploy steps documented in the README
- [ ] Swagger (`/docs`, `/openapi.json`) returns 404 on the live site
- [ ] `short_url` in responses uses the Vercel domain
- [ ] Refresh cookie works on the live site (login survives reload) in Chrome and Safari
- [ ] Rate limiting keys on the real client IP, not Vercel's
- [ ] Click flush and daily cleanup run on Render (visible in logs)

## Agent verifies
- A smoke script against the live URL: health 200; shorten → 201 with a Vercel-domain `short_url`; `curl -i short_url` → 302; signup/login/me/refresh/logout work; an unknown code → 404.
- Playwright against the live URL: the full flow from ticket 12.
- Read Render logs to confirm the worker and beat are running the flush task.

## You verify
- Open the live Vercel URL on your laptop and your phone (Safari): shorten a link, sign up, see the dashboard, reload and stay logged in.
- Open a Short Link from your phone → it redirects; the dashboard Click Count goes up.
- Hammer login 6 times from your laptop → 429; your phone (different IP) can still log in.
- Check Render logs: the flush runs every ~60s.
