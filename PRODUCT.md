# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Anyone who wants to share a long URL as a short one, for places where length matters or looks
bad (chat, social posts, slides). They arrive with a long URL already copied and want a short
URL in a few seconds, with no sign-up (a Creator, anonymous). Creators who sign in to an Account
also see how often each of their short URLs was opened (Click Count) and can delete them.
Visitors who open a short URL never see this app, only a redirect.

## Product Purpose

Turn a long URL into a short URL that sends anyone who opens it to the original page. Success: a
Creator pastes, copies the short URL and leaves in under ten seconds. The project is also a
showcase of the builder's backend skills (fast cached redirects, buffered click counts,
background jobs, rate limiting, token auth).

## Positioning

The short URLs live on the project's own domain, not a third-party shortener's. Anonymous short
URLs need no account but expire after 10 days; Account short URLs never expire.

## Capabilities and Constraints

- Paste a Destination URL (http or https, at most 2048 characters), get a Short Link with a
  7-character Short Code, a Visit button, a Copy button and, for anonymous links, the Expiry.
- The home page also explains what Shorty does (three feature cards that pop out on hover, true facts only) and
  invites visitors to make an account.
- Sign up, Log in and Log out with an email and a password. A signed-in Account sees a dashboard
  with all its Short Links (Short URL, Long URL, day created, Click Count), can make new ones
  (they never expire), copy them and delete them after a confirmation.
- Every endpoint is rate limited; the page must show a readable message for 422 (invalid URL)
  and 429 (too many requests, with how long to wait).
- No custom domains, no custom Short Codes, no QR codes, no sharing buttons, no detailed
  analytics (only the total Click Count), no email verification or password reset.
- Terms in the UI: "Long URL" and "Short URL" are the field labels (the Creator's decision,
  2026-10-24). In code, tickets and docs the glossary terms (Destination URL, Short Link)
  stay, see `CONTEXT.md`.
- Product name: **Shorty** (the Creator's decision, 2026-10-24).

## Brand Commitments

The Creator picked the dark "warm ink and amber" direction (warm near-black page, amber accent, 2px
corners) on 2026-10-24, after looking at three rendered options, and the tinyurl.com layout and flow
as the structural reference. Visual details live in
`DESIGN.md`.

## Evidence on Hand

No testimonials, customers, usage numbers or logo exist. None may be invented in the UI. Anything
made up to show a feature (an example link, a click count) is labelled "Example". Whether the
service is free is not a decided fact; the UI does not say it.

## Product Principles

- One job on the page: paste, shorten, copy. Everything else stays out of the way.
- Plain words. Errors say how to fix the problem; labels are "Long URL" and "Short URL".
- Every state is designed: idle, submitting, success, copied, invalid, rate limited, offline.
- The backend decides; the page shows what the API said, in friendly words, and never hides it.

## Accessibility & Inclusion

WCAG AA contrast for text, 3:1 for the edge of a field, visible keyboard focus, errors in words
and not by color alone, and a field label that is always visible.
