---
name: missing-tool-say-what-to-install
description: When a browser or other tool is unavailable, never just say "I don't have the tool"; use a workaround and name what to install.
metadata:
  type: feedback
---

If something cannot be opened, screenshotted or run, find a way first, and if none exists, tell the Creator exactly which tool to
install ("if you don't have the tool, tell me which tool to install").

**Why:** 2026-10-24 the Creator was angry at the idea of "I don't have the tool" while asking for reference research on other websites.

**How to apply:** in this repo a Node script using `chromium` from `@playwright/test` (run from `frontend/`) can open any site, hover, click and
take screenshots. The Playwright MCP tool does not start because Google Chrome is not installed at /Applications/Google Chrome.app: ask
the Creator to install Chrome (or set `--executable-path` to the project's Chromium). Details in `.notes/session-handoff-2026-10-24.md`.
Related: [[landing-must-be-interactive-and-attractive]].
