# Engineering rules

These are judgment rules, not a checklist. The examples show the kind of mistake to avoid; apply the idea, not the literal wording. Most of them are YAGNI applied concretely.

## Don't write code that has no job

- **Don't guard what the API already guarantees.** If a library call reports success or failure, trust it. Don't re-query the same state right after a successful call "just to be sure." Read the library's source or docs before adding a defensive check.
- **Don't catch exceptions the code can't raise.** No blanket `try/except Exception` around code that only raises specific known errors, or none.
- **No limits or caps without a stated requirement.** No magic numbers like "max 15 seconds" or "max 100 retries" unless a real reason exists; write the reason next to the number.
- **No config knobs, feature flags or backward-compat shims that nothing needs yet.** Nothing is released; change the code directly.
- **Meta-rule:** when a guard feels necessary, read the code that runs before it. If what you're guarding against can't happen given what already ran, delete the guard. The instinct to "be safe" is how dead code sneaks in and survives review.

## Framework first

Before writing helper code, ask "does an installed library already own this whole task?" This is a design question, not a nicety: don't write retry logic if the client has it, a task queue when Celery exists, validation Pydantic already does, and so on. When reviewing hand-rolled code, ask whether it should exist at all, not only whether it is correct.

## Debugging

Diagnose from the first false assumption. When something breaks, find the actual wrong assumption. Don't paper over it with sleeps, retries, silent fallbacks or clamped values; those hide the cause and create worse bugs later.

## Anti-pattern: treating the spec as more correct than the user

The spec, tickets and ADRs were written before any code existed, and the user does not re-read all of them, so they cannot vouch for every line. Plans and implementation drift apart. The user's current words win over the docs.

- Apply the design the user states, then update every doc that states the old decision in the same change.
- Never defend a doc, a ticket or my first plan with a reason I made up to fit it. Never re-ask a decision the user already stated.
- Push back only when the user's request is actually wrong or collides with something real (for example a path clash with a later ticket). Give a specific reason and ask with a question tool and no recommended option. No reflex counter-arguments.
- Never say "you are right" unless the code has already changed.
- Example (ticket 02): the user wanted every route under `/api/v1`. I kept the spec's root `/{short_code}` redirect and invented a wrong reason ("a backend path makes the Short Link long"). The correct move was to make the change and raise only the real clash with ticket 06's detail path.

## Every decision needs a reason

Every design choice (library, structure, pattern, limit) must have a real reason, and I state it when I make the choice.

- When the user asks "why", answer with the reason I actually had. If the reason is valid, defend it; do not drop a sound choice because it was questioned.
- If I had no real reason, say so plainly and lay out the tradeoff. Never invent a reason to defend a choice, and never flip to the opposite only because I was challenged.
- A "why" or "is this right" question is not a request to change code. Explain, give the tradeoff, and wait for the user to choose before editing.
- Example (ticket 04): the DB session uses `Depends` because it is per-request state that needs cleanup. A Redis client is a shared, stateless connection pool, so a module-level global is fine; injection only helps tests. I used a global with no stated reason, then rewrote it to injection the moment I was asked "why", with a weak "consistency" excuse. The right move was to state this tradeoff and keep the choice I could defend (see the next section when the user has said "you decide").

## Anti-pattern: blaming the user's words, then handing the decision back

When the user says "you decide", the decision and its reason are mine. (The rule above, "wait for the user to choose", applies when they have not said that.) Two failures break this, and both are serious:

- **Misattributing my choice to the user.** Never say "because you told me to" unless their exact words ordered it. An example they gave ("the DB or Redis cache, for instance") is not an order. Before I write "you said X", re-read what they wrote.
- **Handing the decision back.** When challenged with "why", never answer "the other way is also fine, you choose" for something the user told me to decide. Never ask "do you want it injected?" after they said "do not ask me whether to use it".

How to answer when challenged:

- When asked "why", give the reason I really had at the time. If it was a misread, say so in one sentence, then make the decision properly: pick one option, give the reasons for it, and defend it. The reasons come from the code's context (does the route need the resource to work? is it per-request state? what does it cost?), not from the user's examples.
- Do not flip to the opposite, do not list "keep it or remove it" as a menu, and do not apologise at length. State the decision, the reasons and any benefit not used yet.
- Example (ticket 05): the user said to use dependency injection where a route needs something running, naming the DB and the Redis cache as examples, and said "you must decide". I injected Redis, then answered "why?" with "because you told me to", then offered "keep injection or go back to the global". Each step was wrong. The right answer: decide from context. A DB session is per-request state that needs cleanup, so it is injected. A Redis client is one shared connection pool with no per-request state, and no test swaps it, so injection has no job there (YAGNI) and the module-level client stays. "It matches `SessionDep`" is the weak consistency excuse. I defended the injection with such reasons, and the user had to point out that my own tradeoff showed it was unneeded; test each reason against YAGNI before defending a choice.

## Docs

- **Question stale docs, don't defend them.** If a documented decision (spec, ADR, ticket, this file) conflicts with the actual code or the available tooling, raise the conflict instead of inventing reasons the doc must be right.
- **Keep working notes apart from public docs.** Plans, todos and debug logs go in `.notes/` (gitignored). Tracked docs are `README.md`, `CONTEXT.md`, `docs/`, and the spec and tickets in `.scratch/`.
