# 16: Landing page: interactive, attractive, and only what the Creator asked to say

**Status:** done (built and approved by the Creator on 2026-10-24)

**Blocked by:** none (version 1 is commit `795e167`; this rework replaces it)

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

## What was built (2026-10-24)
Research: `.notes/ticket-16/research.md` (nine sites, screenshots and videos). Short.io turned out to be the dark URL
shortener the Creator could not find. The Creator chose by looking at three rendered directions and picked **C, warm ink
and amber** (palette in `DESIGN.md`).

Decisions by the Creator: three cards ("No account needed", "All your short URLs in one place", "Analytics"); the only
interaction is a simple pop out on hover, no other animation ("it just pops out the card. That's it").
Decisions by the agent (with reasons): the pop uses a shadow, so `DESIGN.md` now allows one shadow on the hovered card
(the Creator saw it in the render and picked it); the cards hold no link, so they have no Tab stop and no keyboard
version of the pop (a link added only to make Tab work would be invented UI); with reduced motion the card keeps the
fill, border and shadow and does not move.

Files: `features.tsx` (three cards), `index.css` (palette C tokens, `--shadow-pop`), `strings.ts` (`features`; the old
`clicks`, `fast`, sample data removed), `account-band.tsx` unchanged (it takes the new tokens), `DESIGN.md`, `PRODUCT.md`,
`testing.md` (landing risks).

Tests: `features.test.tsx` (5), `e2e/account.spec.ts` "the landing page" (8): texts, no digit but "10 days", no demo
data, exact `rgb()` colours, the hover pop (`translate` 0 -8px, `scale` 1.03, fill, shadow, border), the neighbour stays
still, reduced motion, no horizontal scroll at 1280/1440/1920.
Changed expected value: `shorten.spec.ts` field-edge colour `rgb(105, 112, 120)` -> `rgb(125, 115, 96)`, because the
design's `border-field` changed from #697078 to #7d7360 (the Creator's chosen palette).

Breaks tried by hand, each turned a test red: no rise; movement not gated by `motion-safe`; no lit border; scale 1.05;
old card colour; old page colour; no raised fill; no shadow; id `features` renamed; a digit in a card text; "Example"
label back; a changed card title. One wrong assumption of mine was found by a failing test (Tailwind 4 sets `translate`
and `scale`, not `transform`); the code was right, the test was fixed.
Not tested: touch screens (the hover rule is `@media (hover: hover)`, checked by reading the CSS, not by a touch device).

## Review by a separate agent (2026-10-24), what was fixed
- Real defect, fixed: a card flickered when the pointer rested on its lower edge (the card rises 8px, so its bottom edge
  moved away from the pointer). The hover now belongs to a wrapper that does not move. Test added (red first).
- `DESIGN.md` said card titles are 14 or 16px; they are 18px. Doc fixed. Off-scale 12px spacing replaced by 8px and 16px.
- Tests added: a touch screen does not pop a card, widths 390, 768 and 1024, no link or button inside a card, the
  "Example" check is now case-insensitive. A test that could never fail (removed card titles) was dropped.
- Left as taste: the shadow darkens the neighbouring cards a little; the first and third cards have empty space at the
  bottom because the grid makes the cards equal height.
- Open for the Creator: the form placeholders (`https://example.com/a/very/long/path`, `you@example.com`) are example
  text; the rule "no invented examples" was meant for the landing copy, so they were left.
