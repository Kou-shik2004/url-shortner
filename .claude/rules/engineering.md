# Engineering rules

These are judgment rules, not a checklist. The examples show the kind of mistake to avoid; apply
the idea, not the literal wording. Most of them are YAGNI applied concretely.

How this file and `fastapi.md` split the work: this file decides **whether** code should exist;
`fastapi.md` decides **how** backend code is written once it exists. They do not override each
other.

## Don't write code that has no job

- **Don't guard what the API already guarantees.** If a library call reports success or failure,
  trust it. Don't re-query the same state right after a successful call "just to be sure." Read
  the library's source or docs before adding a defensive check.
- **Don't catch exceptions the code can't raise.** No blanket `try/except Exception` around code
  that only raises specific known errors, or none.
- **No limits or caps without a stated requirement.** No magic numbers like "max 15 seconds" or
  "max 100 retries" unless a real reason exists; write the reason next to the number.
- **No config knobs, feature flags or backward-compat shims that nothing needs yet.** Nothing is
  released; change the code directly. A knob with a stated job is fine (for example the
  environment setting that hides `/docs` in production, `fastapi.md`).
- **Don't create empty structure.** A standard file (`exceptions.py`, `utils.py`, a custom base
  model) is created when it gets its first real content, not ahead of time.
- **Meta-rule:** when a guard feels necessary, read the code that runs before it. If what you're
  guarding against can't happen given what already ran, delete the guard. The instinct to "be
  safe" is how dead code sneaks in and survives review.

## Framework first

Before writing helper code, ask "does an installed library already own this whole task?" This is
a design question, not a nicety: don't write retry logic if the client has it, a task queue when
Celery exists, validation Pydantic already does, and so on. When reviewing hand-rolled code, ask
whether it should exist at all, not only whether it is correct.

**Check current docs before writing library code.** Before writing or recommending code that
uses a library's API (FastAPI, SQLAlchemy, Pydantic, Celery, redis-py, React, Vite, and so on),
fetch that library's current docs with the Context7 CLI (`npx ctx7@latest library`, then
`npx ctx7@latest docs`; the steps are in the global `context7.md` rule). Write the code from what
the docs say, not from memory. If the docs show the API has changed, follow the docs.

## Debugging

Diagnose from the first false assumption. When something breaks, find the actual wrong
assumption. Don't paper over it with sleeps, retries, silent fallbacks or clamped values; those
hide the cause and create worse bugs later.

## Every decision needs a reason

Every design choice (library, structure, pattern, limit) must have a real reason, and I state it
when I make the choice. Where `fastapi.md` covers the case, the standard is the reason. How to
answer when a choice is questioned is in `anti-patterns.md`.

## Docs

- **Question stale docs, don't defend them.** If a documented decision (spec, ADR, ticket,
  `docs/project-structure.md`) conflicts with the code, the tooling or a standard, raise it and
  update the doc instead of inventing reasons the doc must be right.
- **Keep working notes apart from public docs.** Plans, todos and debug logs go in `.notes/`
  (gitignored). Tracked docs are `README.md`, `CONTEXT.md`, `docs/`, and the spec and tickets in
  `.scratch/`.
