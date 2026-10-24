---
name: no-codex-in-project
description: "Codex is not used in this project; don't suggest importing ~/.codex config"
metadata:
  node_type: memory
  type: feedback
  originSessionId: bbd2db42-9fc5-4d1b-a2c8-25e55f620d71
  modified: 2026-10-15T16:51:18.889Z
---

The user does not use Codex for this project, even though `~/.codex/config.toml` exists on the machine.

**Why:** The user said so (2026-10-15) after /init suggested `/import` for the Codex config.
**How to apply:** Don't suggest `/import` or other Codex-related setup in this repo.
