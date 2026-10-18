# By-layer backend layout, because the project is small and has one developer

The backend follows `.claude/rules/fastapi.md` in everything except the folder layout. The standard's by-domain layout (`src/auth/`, `src/links/`, one package per bounded context, from Netflix Dispatch) solves problems of large codebases with many developers: teams owning folders and merge conflicts between features. The source guide (zhanymkanov/fastapi-best-practices) says so itself: organising by file type "works well for microservices or smaller projects", and by-domain was chosen for "our monolith with many domains and modules". This project has one developer and three small areas (auth, links, health), so the code is grouped by layer in `backend/app/`: `core/`, `models/`, `schemas/`, `services/`, `dependencies/`, `exceptions/`, `constants/`, `routers/`, `tasks/`, one file per area inside each. Every other rule of the standard still applies (settings split per area, HTTP-aware exceptions, dependencies that validate, injected clients, async migrations, hidden docs, and so on).

## Considered Options

- By domain, exactly as the guide's tree (`src/{auth,links,health}` with shared files at the `src/` root): tried during the 2026-10-19 refactor; many shared files at the top and per-domain file sets for three tiny areas cost more than they gave one developer.
- By domain with shared infrastructure in `src/core/`: a tidier top level, but still a package per area that this project size does not need.

## Consequences

- One feature is spread over several layer folders (a Short Link change touches `models/link.py`, `schemas/link.py`, `services/links.py`, `routers/links.py`).
- Move to by domain when the team grows past two developers, the areas pass five or six, or one feature routinely touches four or five layer folders (the rule in `fastapi.md`, "Project size decides the structure").
