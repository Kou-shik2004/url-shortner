# All traffic goes through Vercel rewrites to the Render backend

The React app is hosted on Vercel and the FastAPI backend (plus Celery, Postgres, Redis) on Render. Vercel rewrites forward `/api/*` to Render, and `/:short_code` to the backend redirect route `/api/v1/urls/:short_code`, so the browser only ever sees one site. This keeps the refresh-token cookie first-party (cross-site cookies are increasingly blocked) and gives Short Links one clean public domain.

## Consequences

- Every request reaches Render from a Vercel IP. The backend must take the client IP from `X-Forwarded-For` (Uvicorn proxy headers) for per-IP rate limiting, and must not trust that header from any other source.
- Redirects pay one extra proxy hop.
