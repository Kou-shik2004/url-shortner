# Frontend design notes

Distilled from community research (Oct 2026: Reddit, HN, X, YouTube, official docs). Claims were
not independently verified. It is input for the frontend tickets, not a standard. The Creator's
words and `.claude/rules/` win over it (see `CLAUDE.md`, "Which source wins"). Before using any
command or API named here, check the current docs with Context7 (`engineering.md`).

## What slop is, and what fixes it

Slop is the model filling every decision nobody made with the internet average: font, color,
layout, copy, states. Better adjectives do not fix it. What does:

1. Make the decisions before any code.
2. Write them in one small file (`DESIGN.md`).
3. Enforce them with automatic checks, because rules written only in prose are forgotten over a
   long project and the model drifts back to its defaults.

For a CRUD app the goal is coherence, restraint, complete states and real copy, not originality.
A familiar look is fine.

## Known tells to avoid

- Purple or indigo gradients, gradient text, glass effects, glows.
- Cards with a colored stripe on one edge; cards nested in cards.
- Three identical cards with an icon tile above each heading.
- ALL CAPS letter-spaced "eyebrow" labels; "01 / 02" section numbers; `→` on every link.
- Badges or pulsing dots that mean nothing ("LIVE", "verified"). Emoji as icons.
- Inter or Geist chosen by default. Default Lucide icons and default gray palette, unchanged.
- The 2026 Claude look: cream background, italic serif display font, terracotta accent.
- Fade-in on every section. Same radius and shadow on everything. Low-contrast light gray text.
- App-specific: a card for every metric, an "AI insight" banner, tip of the day, every screen
  treated like a landing page, about 30% more information than needed.
- Missing empty, loading, error and validation states (the most important one).
- Generic copy ("Elevate", "Seamless", "Welcome to your Dashboard"). Implementation details
  leaking into UI text.

Slop moves: a fix that spreads becomes the next tell. A ban list alone goes stale; decisions plus
enforcement last.

## What "deliberately designed" means here

- Decisions exist before CSS: exact font pair, at most 4 colors plus neutrals with one accent,
  a type scale with one oversized step, a spacing scale, one radius, a density, and a rule for what
  is allowed to be loud.
- Name colors by job (`primary`, `muted-foreground`, `destructive`), never by look (`blue`).
- Before laying out a screen, write down: the screen type (monitor, operate, compare, configure,
  decide), the one question it answers, and the states it needs.
- Restraint: one main element per screen; progressive disclosure instead of showing everything.
- States: every control has idle, hover, focus, disabled; every data view has loading, empty and
  error; every form has validation, submitting and server error.
- Copy: active verbs ("Save changes", not "Submit"), the same verb through a flow. Errors say how
  to fix the problem. An empty state invites an action. All user-visible text lives in one
  strings file.
- Accessibility (WCAG AA contrast) does not happen unless asked for.
- Uniform tokens with deliberate hierarchy. Do not fight the system: no `rounded-xl` where the
  radius is none.

## How to instruct the agent

1. Start from an existing system (shadcn preset), not a blank page.
2. Ask for 3 visual directions as rendered pages of a real screen with real data; the Creator
   picks one by looking. Turn it into a shadcn preset and tokens.
3. Keep `DESIGN.md` small: tokens and their intent, about 8 product components and when to use
   each (data table, form field, metric tile, empty state, page header, filter bar, dialog,
   toast), what may be loud, a do-not list, 2 or 3 reference apps (not marketing sites). Check it
   with `npx @google/design.md lint` (verify the command first).
4. Build one component index page with every component in every state. The Creator approves it
   once. It is the visual reference for screenshot tests.
5. Then one screen at a time, plan first (screen type, question, states), real API data, real
   copy. Structure and behavior first, looks second. No mock components.
6. Audit first, fix second. A separate critic agent writes a ranked report and does not fix.
   Then a targeted fix of the top issues, leaving intentional choices alone.
7. Feedback from the Creator: point at one element, say what is wrong and what must stay.
8. Do not trust "done". Agents claim "improved spacing" with no visible change. Require
   screenshots and a list of every file touched and why.
9. Bans go in the rules file and the lint. Phrase generation prompts as positive decisions
   (naming a thing to avoid can make the model produce it).
10. Use references for structure and density, not pixels (the model can copy an image exactly).

## Stack and library

- Vite, React, TypeScript, Tailwind, shadcn/ui, TanStack Query. The official FastAPI full-stack
  template uses this plus TanStack Router.
- Treat shadcn as the base of our own design system (we own the code). Change in this order:
  theme tokens in `globals.css`, then a variant, then a wrapper component for a product pattern
  (one `MetricCard`, not four copies), then a one-off `className` (rare).
- Default shadcn looks like everyone else. Pick one non-default preset, then forbid restyling.
  Small swaps that remove tells: change the icon set, the gray palette, the font.
- Mantine and AntD ship more built-in parts (tables, charts); shadcn is the most LLM-friendly
  but needs more assembly.

## Backend wiring

- Generate a typed client from FastAPI's OpenAPI with Hey API `openapi-ts` and its TanStack
  Query plugin. Regenerate on every API change. This is the best guard against invented fields
  and endpoints, because wrong code stops type-checking.
- Real data from day one. No mock data, no hand-written `fetch`.
- The backend owns auth. The UI never gates access alone. No secrets in frontend env vars.
- "Known totals" test for dashboards: load a fixed dataset and check every tile, chart and table
  shows the same numbers.

## Visual checks

- Playwright takes screenshots before a task may be called done. Desktop only: 1280, 1440,
  1920 wide.
- Vision is good at broken layouts and weak at padding and negative space, so pair screenshots
  with automatic checks: lint for raw colors (hex, `bg-blue-500`) and arbitrary values
  (`p-[13px]`), and screenshot regression tests on the main pages.
- Playwright tips: use the accessibility snapshot for navigation and screenshots only when
  needed, to save tokens.

## Tools: what the research said

| Job | Tool | Note |
|---|---|---|
| Eyes | Playwright MCP | Needed by everything else |
| Components | shadcn skill and MCP | Stops wrong props and invented components |
| Design brain and enforcement | Impeccable | Most recommended. Hooks flag values not in `DESIGN.md`. Use the audit side (detect, critique, audit, harden), not "make it bold". Slow and token heavy |
| Design brain for apps | interface-design (Dammyjay93) | Made for dashboards and tools. Less community evidence |
| Reviewer | Anthropic `design` plugin; Vercel web-design-guidelines | Audit only, not for generation |
| Options before building | superpowers brainstorming (visual companion) | Side-by-side mockups |
| Optional | Mobbin MCP (paid), Claude Design and `/design` | `/design` burns tokens, handoff to code is weak |

Skip for app UI: taste-skill, ui-ux-pro-max, silk-design, paid skill packs, and Anthropic
frontend-design (made for landing pages; its 2026 avoid-list is still worth reading).

Use few skills: a placebo test found most popular skills did no better than text of the same
length. Tools that add taste got mixed reviews; tools that check output (screenshots, lint,
independent reviewer) are the ones people keep. At most one design skill.

## Open points against this repo

- Decided (2026-10-23): TanStack Router replaces react-router. The Creator does not know
  frontend and told me to pick the best option and not to follow the frontend parts of the
  tickets. `docs/project-structure.md` is updated. Where a frontend ticket names a tool or
  approach that disagrees with this stack, the ticket is stale and gets updated.
- The Playwright MCP tool needs Google Chrome installed (`npx playwright install chrome` needs sudo). Without it, use the project's own `@playwright/test` Chromium (`npx playwright install chromium`) with a small script for screenshots.
- Our `testing.md` rules still apply to frontend tickets (red first, edge cases, break by hand).
  Screenshot checks add to them and do not replace them.
