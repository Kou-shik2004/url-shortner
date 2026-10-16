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

## Docs

- **Question stale docs, don't defend them.** If a documented decision (spec, ADR, ticket, this file) conflicts with the actual code or the available tooling, raise the conflict instead of inventing reasons the doc must be right.
- **Keep working notes apart from public docs.** Plans, todos and debug logs go in `.notes/` (gitignored). Tracked docs are `README.md`, `CONTEXT.md`, `docs/`, and the spec and tickets in `.scratch/`.
