---
name: Shorty
description: A dark, warm tool. Paste a long URL, get a short URL, copy it. Amber is the only accent; the feature cards pop out under the mouse.
colors:
  background: "#14110d"
  surface: "#1e1a14"
  surface-raised: "#29231a"
  border: "#3b3327"
  border-field: "#7d7360"
  foreground: "#f4eee2"
  foreground-muted: "#ab9f8b"
  primary: "#f5b83d"
  on-primary: "#1a1204"
  destructive: "#ff7a6e"
typography:
  display:
    fontFamily: "Schibsted Grotesk Variable, system-ui, sans-serif"
    fontSize: "56px"
    fontWeight: 700
    lineHeight: 1.08
    letterSpacing: "-0.025em"
  heading:
    fontFamily: "Schibsted Grotesk Variable, system-ui, sans-serif"
    fontSize: "24px"
    fontWeight: 700
    lineHeight: 1.25
    letterSpacing: "-0.015em"
  body:
    fontFamily: "Schibsted Grotesk Variable, system-ui, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.5
  label:
    fontFamily: "Schibsted Grotesk Variable, system-ui, sans-serif"
    fontSize: "14px"
    fontWeight: 600
    lineHeight: 1.4
  url:
    fontFamily: "JetBrains Mono Variable, ui-monospace, monospace"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.4
rounded:
  base: "2px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "16px"
  lg: "24px"
  xl: "48px"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.base}"
    height: "44px"
    padding: "0 20px"
  button-primary-large:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.base}"
    height: "48px"
    padding: "0 24px"
  button-outline:
    backgroundColor: "{colors.background}"
    textColor: "{colors.foreground}"
    rounded: "{rounded.base}"
    height: "44px"
    padding: "0 20px"
  field:
    backgroundColor: "{colors.background}"
    textColor: "{colors.foreground}"
    rounded: "{rounded.base}"
    height: "44px"
    padding: "0 14px"
  card:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.foreground}"
    rounded: "{rounded.base}"
    padding: "24px"
---

## Overview

A small tool with one job: the Creator pastes a long URL and gets a short URL. The name is
Shorty. The top of the home page follows tinyurl.com (the Creator's reference, used for structure
and flow, not pixels): a header bar, then two columns. Heading and one short paragraph on the
left; one card on the right. The result replaces the form inside the same card. Below it the same
page has a grid of feature cards (what Shorty does, true facts only) and an invitation to make an
account. Log in, Sign up and the dashboard use the same header, card and tokens.

Screen types: the home page and the dashboard *operate* ("What is my short URL?"); the feature
grid *explains*. Mood: a warm, dark console (the Creator picked "warm ink and amber" on 2026-10-24
after looking at three rendered directions: navy and mint, graphite and blue, warm ink and amber).
Dark, sharp corners, one warm accent.

## Colors

Names are jobs, not looks. Only neutrals, one accent and one error color.

In code these are the shadcn tokens in `frontend/src/index.css`: `background` is `--background`,
`surface` is `--card` (and `--popover`), `surface-raised` is `--secondary`, `--muted` and `--accent`,
`border` is `--border`, `border-field` is `--input`, `foreground` and `foreground-muted` are
`--foreground` and `--muted-foreground`, `primary` and `on-primary` are `--primary` and
`--primary-foreground`, `destructive` is `--destructive`. Focus uses `--ring` (amber).

- `background` is the page. `surface` is the card. `surface-raised` is hover and subtle fills.
- `foreground` is text; `foreground-muted` is secondary text (6.7:1 on the card, passes AA).
- `primary` (amber) is the only accent. It is used for the primary button, the focus ring, text
  links, the icons of the feature cards and the border of a hovered feature card, and nothing else.
- `destructive` is for errors, always with a message in words (never color alone), and for the one
  button that confirms a delete (inside the confirmation dialog). A row's Delete button is a quiet
  outline button: red in every row would be louder than the amber button.
- `border` is for decoration. `border-field` is the edge of an input (3.7:1 on the card; WCAG
  wants 3:1 for the boundary of a control).

## Typography

Schibsted Grotesk for text, JetBrains Mono for URLs (a URL is data; mono lets the Creator read
every character). Two big steps. `display` is used once, for the home page heading (56px at most; the CSS
scales it down on narrow screens with `clamp(2.25rem, 1.25rem + 3vw, 3.5rem)`). `heading`
(24px) is for the title of a page or of a page section (Dashboard, "What you get with Shorty").
The title of a feature card is 18px (semibold). Everything else is 14px or 16px.

## Layout

Desktop first: checked at 1280, 1440 and 1920 wide. Content is capped at a readable width and
centered; the card is about 560px wide. Under about 900px the two columns stack, heading first.
Spacing uses the 4/8/16/24/48 scale only. Density: medium; controls are 44px high (48px for the
one large button).

## Elevation & Depth

Depth comes from `surface` against `background` and a 1px `border`. The one exception: a feature
card that is hovered pops out. It rises 8px, grows 3%, takes the `surface-raised` fill, lights its
border in `primary` and gets one shadow (`--shadow-pop`: 0 18px 40px, black at 50%). With reduced
motion it keeps the fill, border and shadow and does not move. No other shadows, no glows, no blur.

## Shapes

One radius: 2px, on every control and the card. No pills, no mixed radii.

## Components

- **Button primary** (amber): the one main action in view. "Shorten URL" before a result.
  Large size for "Shorten another URL" after a result.
- **Button outline**: secondary actions: "Visit URL", "Copy". After a copy, the label changes
  to "Copied" for a moment.
- **Field**: a labeled input. Label above ("Long URL", "Short URL"). Invalid state: red border
  plus a message below it in words.
- **Short URL field**: read-only, JetBrains Mono, with a copy icon button inside it.
- **Alert**: form-level errors the field cannot hold (rate limit). Icon, short title, how to fix.
- **Card**: the container for a form or a result. Never nested in another card. Its title is a
  real heading (h1 on Log in and Sign up, h2 elsewhere).
- **Feature card** (home page): an amber icon beside a title, then one sentence. No picture, no
  example data, no numbers except the approved "10 days". It pops out on hover (see Elevation).
  The hover belongs to a wrapper that never moves, so a pointer resting on a card's lower edge does
  not make it flicker. The cards hold no link or button, so there is nothing to focus and they do not take a Tab stop;
  the pop is a hover effect only (the Creator asked for a simple pop, 2026-10-24). On a touch
  screen the card shows as it rests. Three cards: "No account needed", "All your short URLs in one
  place", "Analytics" (the total Click Count only, said that way).
- **Auth form**: Email and Password fields, one primary button, a link to the other page. The
  password rule (8 to 128 characters) is shown under the field on Sign up before a mistake can
  happen, because sign-up allows 3 requests a minute and a rejected one counts.
- **Table** (dashboard): a real table of the Account's short URLs: Short URL (an amber text
  link, shown without `http://` or `https://`; the link and the copied text keep the full URL),
  Long URL (cut off, full text in a tooltip), day created, clicks (right-aligned), and Copy and
  Delete as quiet icon buttons. The word shows in a tooltip on hover and on keyboard focus; the
  accessible name stays "Copy <short URL>" and "Delete <short URL>". After a copy the icon is a
  check and the tooltip says "Copied" (a refused copy: a warning icon and "Could not copy").
- **Alert dialog**: confirms a delete. The page behind it is dimmed with the page color, no blur.
- **Empty state** and **Skeleton**: an empty dashboard invites the next action; loading shows
  bars in the shape of the table, a header row and three rows (they pulse only when the visitor
  allows motion).

Shown after a result, in this order: Long URL (read-only), Short URL (with copy icon), the
Expiry line, the button row (Visit URL, Copy), then "Shorten another URL". No QR code, no
Share, no tabs and no recent-links list on the home page (an Account's links are on its dashboard).

## Do's and Don'ts

**Do**
- Use the words **URL**, **Long URL** and **Short URL**. Never "web address", "link" in the
  form labels, or "tiny URL".
- Use theme tokens (`bg-primary`, `text-muted-foreground`). Colors have jobs.
- Give every state: idle, focus, filled, submitting, success, copied, error 422, error 429,
  network error.
- Write errors that say how to fix the problem. Keep all text in `src/strings.ts`.
- Show the Expiry as a literal date and time in the Creator's time zone ("2 November 2026 at 16:23"): the link stops working at that moment, so a date alone would mislead.

**Don't**
- No gradients, gradient text, glows, glass, pulsing dots, emoji. Shadows only on the hovered feature card.
- No numbers, limits or example data in marketing copy unless the Creator asked for them (the Creator,
  2026-10-24: "who asked you these numbers?"). A limit may appear in an error message that helps fix a mistake.
- No static page of cards: the feature cards on the home page respond to hover (ticket 16).
- No second accent color. Amber is never used for decoration or for errors.
- No raw hex or Tailwind palette classes (`bg-blue-500`) and no arbitrary values (`p-[13px]`).
- No ALL CAPS eyebrow labels, section numbers, or `→` on every link.
- No card inside a card, no icon tile above a heading (the icon sits beside the title, without a
  tile), no fade-in on every section, no animation beyond the card pop.
- No QR code, Share button, tabs or plan upsell (TinyURL has them; this app does not).

## References

- tinyurl.com home page: layout and flow (hero + one card, result replaces the form, button
  row, "shorten another"). Structure only.
