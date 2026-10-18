# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

URL shortener, personal project. Monorepo: `backend/` (FastAPI + Celery) and `frontend/` (React + Vite).

## Rules (`.claude/rules/`, loaded every session)

- `engineering.md`: YAGNI, framework-first, debugging, stale docs, working notes.
- `git.md`: commit format, one commit per ticket, no AI attribution.
- `testing.md`: tests must be able to fail; expected values from the spec, edge-case review, mutmut.

## Requirements and references (read when relevant)

- Spec: `.scratch/url-shortener-v1/spec.md`. Tickets: `.scratch/url-shortener-v1/issues/`.
- Folder layout, libraries, quality gates, dev workflow: `docs/project-structure.md`.
- Domain glossary: `CONTEXT.md`. Use its terms in code, tests and tickets; never say "user" (it is Creator, Account or Visitor).
- Decisions: `docs/adr/`.
- `docs/current_idea.md` is an early draft, superseded by the spec.

## Spec and tickets are a rough plan

The spec, tickets and ADRs were written before any code existed. Treat them as a starting plan that implementation refines. When building shows a better choice, raise it; once agreed, update every doc that states the old decision (spec, ADRs, later tickets) in the same change, so the docs stay the single source of truth. Example: Redis was split into main and cache instances during ticket 01 (ADR 0005).

## Agent skills

### Issue tracker

Issues and specs live as local markdown files under `.scratch/<feature>/`. See `docs/agents/issue-tracker.md`.

### Triage labels

Default five-role vocabulary (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`) plus a repo-only `done` for finished tickets, recorded as a `Status:` line in each issue file. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `CONTEXT.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.
