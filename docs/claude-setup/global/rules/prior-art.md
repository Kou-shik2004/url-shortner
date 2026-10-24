# Look at existing projects before building an unfamiliar feature

When a feature is unfamiliar to me, do not rush to write it from scratch. First look for similar open-source
projects on GitHub, and only then decide how to build it.

## Steps

1. **Search GitHub** for projects that do something similar.
2. **Keep only good sources:** actively maintained (recent commits, issues answered) and with a clear license.
3. **Compare** how each one does it: the approach, the dependencies it needs, and its known issues (open issues,
   bug reports, fixes in merged pull requests).
4. **Draw from proven designs.** Take the idea and the lessons, then write the code for this project.

## Limits

- Do not copy source code whose license is incompatible with this project, or whose origin or license is unknown.
- When a project's license is unclear, use it only to learn the approach; never paste its code.
- Say which projects were looked at and what was taken from each, so the Creator can check the choice.

## When this does not apply

A feature I already know well and that the installed libraries cover (see "Framework first" in a project's
`engineering.md`) does not need a search. This rule is for features I do not know.
