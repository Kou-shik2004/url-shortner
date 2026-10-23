# All traffic goes through Vercel rewrites to the Render backend

The React app is hosted on Vercel and the FastAPI backend (plus Celery, Postgres, Redis) on Render. Vercel rewrites forward `/api/*` to Render, and `/:short_code` to the backend redirect route `/api/v1/urls/:short_code`, so the browser only ever sees one site. This keeps the refresh-token cookie first-party (cross-site cookies are increasingly blocked) and gives Short Links one clean public domain.

## Consequences

- Every request reaches Render from a Vercel IP. The backend must take the client IP from `X-Forwarded-For` for per-IP rate limiting, and must not trust that header from any other source.
- Trust comes from a shared secret, not from an address. Vercel's outgoing IPs are not fixed, and anyone can call the Render URL directly with a made-up header. So Vercel adds a secret request header (`X-Origin-Secret`) to every rewrite, and the backend reads `X-Forwarded-For` only on a request whose header equals `RATELIMIT_PROXY_SECRET`. Vercel's own docs describe this pattern. Uvicorn's proxy-header handling must stay off: `FORWARDED_ALLOW_IPS=*` would make Uvicorn trust any header and bypass the secret.
- Redirects pay one extra proxy hop.
