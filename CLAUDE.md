# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

URL shortener, personal project. Monorepo: `backend/` (FastAPI + Celery) and `frontend/` (React + Vite).

## Rules (`.claude/rules/`, loaded every session)

- `engineering.md`: YAGNI, framework-first, debugging, stale docs, working notes.
- `git.md`: commit format, one commit per ticket, no AI attribution.

## Requirements and references (read when relevant)

- Spec: `.scratch/url-shortener-v1/spec.md`. Tickets: `.scratch/url-shortener-v1/issues/`.
- Folder layout, libraries, quality gates, dev workflow: `docs/project-structure.md`.
- Domain glossary: `CONTEXT.md`. Use its terms in code, tests and tickets; never say "user" (it is Creator, Account or Visitor).
- Decisions: `docs/adr/`.
- `docs/current_idea.md` is an early draft, superseded by the spec.

## Agent skills

### Issue tracker

Issues and specs live as local markdown files under `.scratch/<feature>/`. See `docs/agents/issue-tracker.md`.

### Triage labels

Default five-role vocabulary (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`), recorded as a `Status:` line in each issue file. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `CONTEXT.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.
