---
name: plans-short-with-reasons
description: "Plans must be short, plain, and give a real reason for every step; FKs always need an explicit ON DELETE"
metadata:
  node_type: memory
  type: feedback
  originSessionId: b4a2c16b-ef83-40f4-bc25-0dd76051892f
  modified: 2026-10-19T08:55:49.071Z
---

Write plans as short steps, each with **what** and **why** in plain words. No dense paragraphs, no code-level detail the Creator must decode.

**Why:** 2026-10-19, ticket 06: the Creator rejected a dense plan ("I cannot read an idiotic plan") and found steps with no reason or a weak one ("no feature deletes an Account" to skip ON DELETE).

**How to apply:** one section per change, a table or short bullets, a "Why" line on each. Every foreign key states its ON DELETE rule (CASCADE / RESTRICT / SET NULL / SET DEFAULT) with a reason; never skip it on YAGNI grounds. Related: [[standard-is-the-standard]].
