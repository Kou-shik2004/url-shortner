---
name: agent-picks-libraries
description: Choose libraries/versions myself via web research; only ask the user real design decisions
metadata:
  type: feedback
---

Don't ask the user to choose between libraries (JWT lib, hashing lib, linters, etc.). Research current, maintained options with Firecrawl/web search, pick the latest stable, state the choice briefly with a one-line reason.

**Why:** User: "for the libraries… you yourself decide which is the latest… don't ask me silly questions!"
**How to apply:** Ask only about design/architecture trade-offs that change behavior or structure (folder layout, async vs sync, etc.). Chosen stack is recorded in CLAUDE.md. Related: [[interview-via-askuserquestion]].
