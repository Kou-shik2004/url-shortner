# URL Shortener

Monolith URL shortener.

## Stack (tentative)

- Python, FastAPI
- PostgreSQL
- Redis
- Celery
- Docker Compose

## Features

1. Shorten URL — Base62 encode from Postgres auto-increment ID
2. Redirect — 302, cache-aside with Redis
3. Click counting — Redis INCR on redirect, Celery flushes to Postgres
4. Rate limiting — sliding window counters in Redis
5. Stats API — clicks over time, top links
6. JWT auth — signup, login; redirect is public
7. Tests — pytest + k6 load testing
8. CI — GitHub Actions
9. Frontend — simple landing page + stats dashboard, Vercel
10. Docker Compose — one command local dev

## Out of scope

No custom domains, no geo tracking, no Kubernetes, no microservices, no URL expiration, no QR codes, no link editing.