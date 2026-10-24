---
name: landing-must-be-interactive-and-attractive
description: Creator judges UI by looking and wants interactive, attractive, dark-themed pages; static HTML-looking cards were rejected. Research references with hover states.
metadata:
  type: feedback
---

The Creator does not know frontend but expects the installed design skills (impeccable, shadcn, frontend-design) and
`docs/frontend-design.md` to produce something attractive and **interactive**: hover and focus reveals, small animated demos, not static cards.

**Why:** 2026-10-24: "Everything feels like HTML and CSS. Nothing is interactive except the Shorten URL button ... What color scheme do you
follow? ... so unattractive ... the overall UI is very boring." They pointed at bitly.com's cards (hover reveals a dark panel with a
checklist and buttons; animated mock UIs) as an example of quality, explicitly not to copy.

**How to apply:** research real references with screenshots including hover states, render 3 directions of the real page, let the Creator pick
by looking, then build; keep it dark; respect `prefers-reduced-motion`. Tickets 16 and 17 hold the details. See [[no-invented-numbers-in-copy]],
[[missing-tool-say-what-to-install]].
