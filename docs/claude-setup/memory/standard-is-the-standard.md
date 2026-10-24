---
name: standard-is-the-standard
description: "Apply fastapi.md's code rules fully without asking; only the folder layout follows project size (by layer here)"
metadata:
  node_type: memory
  type: feedback
  originSessionId: a888316f-cb7d-4a5b-b106-2f53945340e1
  modified: 2026-10-18T22:24:04.438Z
---

Apply the adopted standard (`.claude/rules/fastapi.md`) fully and without asking when it covers a choice. Exception: the **folder layout** depends on team and project size. Small (one or two developers, a few areas) means by layer; large means by domain. This project uses by layer (ADR 0006).

**Why:** On 2026-10-19 the Creator first said "the standard is the standard, no matter the project size", and I applied the by-domain `src/` layout. On reading the original guide, it says by-file-type "works well for microservices or smaller projects". The Creator then decided that every code rule stays and only the structure adapts to size. They want one reusable standard that starts by asking: how many developers, how big?

**How to apply:** Never skip a code rule (async, Pydantic, dependencies, errors, DB, migrations, docs, testing) because a project is small. Choose the layout with the size rule in fastapi.md. Before applying any rule taken from an outside source, read the original source; our summary may have dropped context. Related: [[agent-picks-libraries]].
