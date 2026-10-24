---
name: redis-naming
description: "Call the two Redis instances \"general Redis\" and \"cache Redis\"; never \"main Redis\""
metadata:
  node_type: memory
  type: feedback
  originSessionId: 7f1f77b2-df17-43b8-8c96-795e264c6817
  modified: 2026-10-19T14:46:23.713Z
---

The Redis holding Click counters, the Celery queue, refresh tokens (and rate limits) is the
**general Redis**. The redirect cache instance is the **cache Redis**. Never say "main Redis"
(ADR 0005 used it; the Creator rejected it on 2026-10-19 and found it confusing).

**Why:** the Creator sees the cache Redis as the important one; "main" for the other one misled them.
**How to apply:** use these names in plans, code comments, docs and answers; when a doc still says
"main Redis", rename it in the same change. See [[standard-is-the-standard]].
