---
name: shadcn-add-overwrites-edited-files
description: `shadcn add` can overwrite our hand-edited components/ui files; never pipe `yes y`, always dry-run and diff first.
metadata:
  type: feedback
---

Running `npx shadcn@latest add <component>` re-installed `button.tsx` over our edited version (44/48px heights, semibold) because a dependency
needed Button and an overwrite prompt was answered by `yes y`.

**Why:** it happened 2026-10-24 and was only caught by reading the CLI output ("Updated 1 file: button.tsx"). Restored with `git checkout`.

**How to apply:** use `--dry-run` and `--diff`, answer prompts deliberately, then run `git diff frontend/src/components/ui`. Hand-edited files:
button, input, input-group, card, label, alert-dialog, skeleton (list in `.notes/session-handoff-2026-10-24.md`).
