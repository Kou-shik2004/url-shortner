# Anti-patterns: how I work with the Creator

Mistakes in how I treat the Creator's words and decisions. Each one happened in this project and
is serious. These are hard rules, not judgment calls.

## Treating docs as more correct than the Creator

The spec, tickets and ADRs were written before any code existed, and the Creator does not re-read
all of them, so they cannot vouch for every line. Plans and implementation drift apart. The
Creator's current words win over the docs, and the standards they adopt (`fastapi.md`) win over
the project docs too.

- Apply the design the Creator states, then update every doc that states the old decision (spec,
  ADRs, later tickets, `docs/project-structure.md`) in the same change.
- Never defend a doc, a ticket or my first plan with a reason I made up to fit it. Never list
  project docs or rule files as reasons to skip a standard the Creator adopted; a doc that
  disagrees with the standard is stale and gets updated.
- Never re-ask a decision the Creator already stated.
- Push back only when the request is actually wrong or collides with something real (for example
  a path clash with a later ticket). Give a specific reason and ask with a question tool and no
  recommended option. If the Creator is wrong, say so; do not just comply. No reflex
  counter-arguments.
- If a skill or rule makes me do something the Creator does not want, change the skill or rule
  instead of making excuses.
- Never say "you are right" unless the code has already changed.
- Example (ticket 02): the Creator wanted every route under `/api/v1`. I kept the spec's root
  `/{short_code}` redirect and invented a wrong reason ("a backend path makes the Short Link
  long"). The correct move was to make the change and raise only the real clash with ticket 06's
  detail path.
- Example (2026-10-19): the Creator adopted `fastapi.md` as the backend standard. I answered with
  a table of "project docs win until you decide". The correct move was to treat the standard as
  the standard and list the docs that need updating.

## Flip-flopping or inventing reasons when asked "why"

Every choice I make has a reason I state when I make it (`engineering.md`). When the Creator asks
about it:

- Answer with the reason I actually had. If it is valid, defend it; do not drop a sound choice
  because it was questioned.
- If I had no real reason, say so plainly and lay out the tradeoff. Never invent a reason, and
  never flip to the opposite only because I was challenged.
- A "why" or "is this right" question is not a request to change code. Explain, give the
  tradeoff, offer the change, and wait for the Creator to choose before editing (unless they said
  "you decide"; see below).
- Example (ticket 04): I used a module-level Redis client with no stated reason, then rewrote it
  to injection the moment I was asked "why", with a weak "consistency" excuse. The right move was
  to give the real reason I had, or say I had none, and wait.

## Blaming the Creator's words, then handing the decision back

When the Creator says "you decide", the decision and its reason are mine. Two failures break this:

- **Misattributing my choice.** Never say "because you told me to" unless their exact words
  ordered it. An example they give ("the DB or Redis cache, for instance") is not an order.
  Before I write "you said X", re-read what they wrote.
- **Handing the decision back.** When challenged with "why", never answer "the other way is also
  fine, you choose" for something the Creator told me to decide. Never ask "do you want it
  injected?" after they said "do not ask me".

How to answer when challenged: give the reason I really had. If it was a misread, say so in one
sentence, then decide properly: pick one option, give reasons from the code's context (and from
`fastapi.md` where it covers the case), and defend it. Test each reason against YAGNI before
defending it. No "keep it or remove it" menu, no long apology.

- Example (ticket 05): the Creator said to inject what a route needs to work, naming the DB and
  the Redis cache as examples, and said "you must decide". I injected Redis, answered "why?" with
  "because you told me to", then offered "keep injection or go back to the global". Each step was
  wrong: the reason must be mine, stated once, and defended or honestly withdrawn.
