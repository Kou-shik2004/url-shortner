---
name: verify-every-ticket
description: Every ticket/feature needs agent self-verification AND human verification steps; never size work by hours
metadata:
  type: feedback
---

Each ticket must say how the AI verifies its own work (automated tests/commands it runs and must pass) and how the user can verify the AI (manual Swagger/curl/redis-cli/browser steps with expected results). Build component by component so each piece is verified before moving on. Don't split or size tickets by estimated hours — split by what needs doing.

**Why:** User: "after each and every feature… the AI should have a way to verify itself… I should be able to verify the AI… don't even focus on the hours."
**How to apply:** In to-tickets/implement work, include "Agent verifies" and "You verify" sections; when finishing a ticket, run the checks and report results before moving on. Related: [[current-idea-not-binding]].
