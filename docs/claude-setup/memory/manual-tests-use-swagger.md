---
name: manual-tests-use-swagger
description: Manual test guides use Swagger + a browser tab; the terminal only for docker compose and DB/Redis peeks
metadata:
  node_type: memory
  type: feedback
  originSessionId: 35e2ae8e-4638-4cf7-94c6-6c7c99d59a87
  modified: 2026-10-19T16:16:58.149Z
---

Manual test guides for the Creator use **Swagger** (`http://localhost:8000/docs`, Authorize
button for tokens) for every API call, and a **browser tab** for opening Short Links (Swagger's
Execute follows the 302 and hits CORS). The terminal is only for `docker compose
stop/start/pause`, logs, and short Redis/Postgres checks. No curl scripts, no shell helpers.

**Why:** the Creator was angry at a ticket 07 guide written entirely as curl + shell functions;
Swagger is faster for them.
**How to apply:** every "You verify" / manual test doc; tickets' "You verify" sections too.
Related: [[verify-every-ticket]].
