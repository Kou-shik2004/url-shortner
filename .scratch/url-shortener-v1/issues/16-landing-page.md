# 16: Landing page: interactive, attractive, and only what the Creator asked to say

**Status:** ready-for-agent (rework: the first version was rejected by the Creator on 2026-10-24)

**Blocked by:** none (the first version exists, uncommitted, in `frontend/src/components/features.tsx`)

**What to build:** The home page below the hero form: a short section about what Shorty does, in cards that are
**interactive** (hover and focus), with a colour scheme the Creator finds attractive. The Creator does not know frontend
but judges by looking, so the process in `docs/frontend-design.md` applies: research real references with screenshots
(including hover states), render **3 directions** of the real page, the Creator picks by looking, then build.

## What the Creator said about version 1 (2026-10-24, their words, grouped)

**It is static and boring**
- "This whole thing is not even interactive. It's very static. Everything feels like HTML and CSS. Nothing is interactive
  except the Shorten URL button. The cards are not interactive."
- "What color scheme do you follow? This is not even right ... you have frontend design skills, a lot of skills that you
  installed, a clear frontend guideline that I gave you, and this is so unattractive." / "The overall UI is very boring."
- The Creator wants a **dark-themed** look but could not find a dark URL shortener to point at. If one can be found, look at
  it (see "References").

**Words and numbers nobody asked for**
- "Who asked you that it is a 7-character code? Paste a URL up to 2048 characters? Who asked you these numbers?" and
  "Who told you to give the example? They just have to know it will be a short URL." -> **No limits, numbers or example
  data in the marketing copy.** (Limits may appear in error messages that help fix a mistake, e.g. "limit is 2048".)

**Card by card**
- "No account needed. A short URL you make without signing in works for 10 days." -> **good, keep the wording.**
  Its "Day 1 ... Expires" bar -> **unnecessary, remove.**
- "Keep short URLs as long as you like" -> **unnecessary** ("they know it never expires because they have an account").
- "Know how often a short URL is opened" with the made-up 128 clicks -> **unnecessary as an example.** "You can say
  *analytics* as a feature." (Our analytics is only the total Click Count: say that honestly, no fake numbers.)
- "Opens straight away" -> "everybody knows it goes to the long URL ... not even a feature, not attractive" -> **remove.**

**Reference for the quality of interaction (not to copy)**
- bitly.com home page cards (images in `.notes/reference/bitly-cards-*.png`): each card shows a small animated mock UI
  (a short link, a UTM chip with "+ Add", a redirect row, a "Dynamic routing" toggle, an analytics insight card) and
  **on hover a dark panel slides over the card with a checklist and two buttons** ("Get started for free", "Learn more").
- "You should not copy the same thing, and we don't have the same features, but see how good it is compared to our
  design. Just one example. You can open as many URLs at once as you can."
- "If you are not able to open websites and take a screenshot, tell me what tools you need. I'll install it."

## Plan for the next session
1. **Research.** With Playwright (a script using the project's Chromium works: `@playwright/test`, see the handoff),
   open bitly.com and other references, take screenshots **and hover/focus states** (hover each card, capture before/after).
   Candidates to look at (unverified, chosen by name only): dub.co, short.io, rebrand.ly, t.ly, and dark interactive SaaS
   landing pages for the interaction style (linear.app, vercel.com, resend.com). Record what makes them good in
   `.notes/ticket-16/research.md` (structure and behaviour, not pixels).
2. **Decide the content with the Creator** (use AskUserQuestion). Honest facts only (`PRODUCT.md`): the product is small
   (shorten, optional account, 10-day expiry without one, list and delete links, total click count). A short, attractive
   page beats a padded one. Do not invent features, numbers, customers or claims.
3. **Colour scheme and look.** Re-open the palette in `DESIGN.md` with the `impeccable` skill (dark base kept; richer,
   more attractive accents and surfaces). Show **3 rendered directions** of the real home page (brainstorming skill, visual
   companion; start it detached, see the handoff). The Creator picks by looking. Update `DESIGN.md` tokens and
   `index.css` in the same change.
4. **Interaction.** Cards respond to hover and keyboard focus (a reveal panel or a small live demo), with a real
   `prefers-reduced-motion` fallback. Any demo data is labelled "Example". Touch devices get the same content without hover.
5. **Build, test, verify.** Vitest for content and a11y, Playwright for hover/focus and no horizontal scroll at
   1280/1440/1920, screenshots, a separate critic agent (audit only), then fix the top issues.

## Done when
- The Creator, looking at the running page, says it is attractive and interactive.
- No number, limit or example is in the copy unless the Creator asked for it (add this check to the tests).
- `DESIGN.md` and `PRODUCT.md` match what was built.

## Version 1 (to be replaced)
Header with Features / Log in / Sign up, five static feature cards (`features.tsx`, `strings.features`), an account call
to action (`account-band.tsx`), footer. Its tests (`features.test.tsx`, parts of `account-band.test.tsx`, the landing
block of `e2e/account.spec.ts`) must be rewritten with the new content. The header, footer, hero and call to action
structure can stay if the Creator likes them.
