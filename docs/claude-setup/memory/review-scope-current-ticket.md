---
name: review-scope-current-ticket
description: Code reviews judge only the current ticket; report serious issues and doc mismatches, skip nitpicks and future-ticket worries
metadata:
  type: feedback
---

When reviewing (including /code-review after /implement), judge the work against the current ticket only. Report and fix: real bugs, serious problems, and docs that contradict a decision we changed. Leave out: small refactors (helpers for two repeated lines), "this will be dead code in ticket N", "unused yet" items (functions, libraries like time-machine) that later tickets will use, and commit-message nitpicks on already-made commits.

**Why:** the user found a full smell-by-smell review of ticket 01 to be micromanaging; the project is built ticket by ticket, so things unused today are expected.

**How to apply:** filter sub-agent review findings before presenting them; tell review sub-agents the scope rule in their prompt. Related: [[verify-every-ticket]].
