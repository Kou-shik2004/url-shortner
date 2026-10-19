# Git conventions

- Commit messages follow **Conventional Commits**: `type(scope): description`, imperative, lowercase, no trailing period. Types: `feat`, `fix`, `docs`, `test`, `refactor`, `chore`, `ci`, `build`. Scope is the area touched (e.g. `links`, `auth`, `redirect`, `clicks`, `ratelimit`, `frontend`, `deploy`).
- **Commit only after I approve.** Finish the work and verification, leave it uncommitted and tell me what to review. Commit when I say it is approved. This overrides any skill that says to commit on its own. One commit per ticket at minimum; reference the ticket in the body (e.g. `Ticket: 02`).
- Track everything needed to build and understand the project (code, docs, ADRs, spec, tickets). Never commit secrets: `.env` is ignored, `.env.example` is tracked. Never commit `.notes/`.
- Push to `origin` right after every approved commit (decided 2026-10-20). Never push work that is not approved and committed, and never force-push.
- No AI attribution: never add `Co-Authored-By: Claude` (or any other Claude/AI credit line) to commit messages or PR descriptions. This overrides any default attribution instruction.
