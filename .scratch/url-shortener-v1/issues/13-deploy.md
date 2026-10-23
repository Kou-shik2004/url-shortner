# 13: Deploy

**What to build:** The app runs on a public URL. The backend (FastAPI, Celery worker, Celery beat, Postgres, general Redis and cache Redis, ADR 0005) runs on Render, and the React app on Vercel. Vercel rewrites forward `/api/*` to Render, and `/:short_code` to `/api/v1/urls/:short_code`, so Short Links, the API and the dashboard share one domain and the refresh cookie is first-party. Vercel adds a secret header to every rewrite and the backend trusts `X-Forwarded-For` only on requests that carry it, so rate limiting sees real Visitor IPs (ADR 0004, ticket 10). The public base URL is set to the Vercel domain. See ADR 0004.

**Blocked by:** 09, 10, 12

**Status:** ready-for-agent

- [ ] Render services: web (api, runs migrations on deploy), worker, beat, Postgres, two Key Value instances (general `noeviction`, cache `allkeys-lfu`)
- [ ] Vercel project with rewrites for `/api/*` and `/:short_code` → `/api/v1/urls/:short_code`; SPA routes still work
- [ ] Env vars set on both platforms (secrets not committed): on Render `ENVIRONMENT=production`, `DATABASE_URL`, `REDIS_URL`, `AUTH_JWT_SECRET`, `LINKS_PUBLIC_BASE_URL`, `LINKS_CACHE_REDIS_URL`, `RATELIMIT_PROXY_SECRET` (a long random value, the same one Vercel sends) and the other `RATELIMIT_` values if changed; `FORWARDED_ALLOW_IPS` is left unset; deploy steps documented in the README
- [ ] Swagger (`/docs`, `/openapi.json`) returns 404 on the live site
- [ ] `short_url` in responses uses the Vercel domain
- [ ] Refresh cookie works on the live site (login survives reload) in Chrome and Safari
- [ ] Vercel adds the header `X-Origin-Secret` (value from an environment variable) to every rewrite to Render, using a request-header transform on the route (check the current Vercel docs for the exact `vercel.json` form)
- [ ] Rate limiting keys on the real client IP, not Vercel's. Check on the live site what Render actually forwards for a request that came through Vercel (print `X-Forwarded-For` and `X-Real-IP` once): ticket 10 reads the first address of `X-Forwarded-For`, and if Render or its proxy puts another address first, change `client_ip` in `app/services/ratelimit.py` to read the right header
- [ ] A request sent straight to the Render URL with a made-up `X-Forwarded-For` is counted by the address that connected, not by the header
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
