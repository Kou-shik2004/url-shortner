# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

URL shortener, personal project. Monorepo: `backend/` (FastAPI + Celery) and `frontend/` (React + Vite).

## Rules and standards (`.claude/rules/`)

Each file has one job. They are written not to overlap; if two ever seem to clash, raise it instead of picking one.

| File | Loads | Kind | What it covers |
|---|---|---|---|
| `git.md` | every session | Hard rule | Commit format, commit only after approval, push after every approved commit, no AI attribution |
| `testing.md` | every session | Hard rule | Required test workflow per ticket: red first, edge cases, breaking the code by hand, where expected values come from |
| `anti-patterns.md` | every session | Hard rule | How I treat the Creator's words: docs never beat the Creator, no invented reasons, no flip-flopping, no blaming, no handing a decision back |
| `engineering.md` | every session | Judgment | Whether code should exist (YAGNI), framework first, current library docs via Context7, debugging, every decision needs a reason, stale docs |
| `fastapi.md` | `backend/**/*.py` | Standard | How backend code is written: async, Pydantic, dependencies, DB, migrations, API docs, tests; the folder layout follows project size (by layer here, ADR 0006) |

- Hard rules are followed every time. Judgment rules are applied with thought; the examples show the idea, not literal wording.
- A standard applies whenever the code being written touches that area. `engineering.md` decides whether code exists; `fastapi.md` decides how it is written.

## Which source wins

1. The Creator's current words.
2. The rules and standards above.
3. Project docs: spec, tickets, ADRs, `docs/project-structure.md`. They were written before any code existed and are a rough plan. When the Creator, a standard or the code shows a better choice, update every doc that states the old decision in the same change, so the docs stay the single source of truth. Example: Redis was split into general and cache instances during ticket 01 (ADR 0005).

## Requirements and references (read when relevant)

- Spec: `.scratch/url-shortener-v1/spec.md`. Tickets: `.scratch/url-shortener-v1/issues/`.
- Folder layout, libraries, quality gates, dev workflow: `docs/project-structure.md`.
- Load testing (ticket 18): `docs/load-testing.md`. When asked to "continue the load testing", read it first: it holds the state, the Ubuntu machine setup, the runs in order and what to commit. The Claude settings, rules and memory that travel between machines are in `docs/claude-setup/`.
- Frontend design (slop tells, process, tools, wiring): `docs/frontend-design.md`. Read it before any frontend ticket.
- Domain glossary: `CONTEXT.md`. Use its terms in code, tests and tickets; never say "user" (it is Creator, Account or Visitor).
- Decisions: `docs/adr/`.
- `docs/current_idea.md` is an early draft, superseded by the spec.

## Agent skills

`.claude/skills/` holds a copy of the `mattpocock-skills` plugin (v1.2.3, MIT, `LICENSE-mattpocock-skills`), committed so cloud sessions, which load no user plugins, get the same skills. To update, copy the newer plugin's skill folders over it.

### Issue tracker

Issues and specs live as local markdown files under `.scratch/<feature>/`. See `docs/agents/issue-tracker.md`.

### Triage labels

Default five-role vocabulary (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`) plus a repo-only `done` for finished tickets, recorded as a `Status:` line in each issue file. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `CONTEXT.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.
