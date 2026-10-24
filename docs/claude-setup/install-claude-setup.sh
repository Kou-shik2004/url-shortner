#!/usr/bin/env bash
# Puts the Creator's Claude Code setup on this machine, from the copy in this folder:
#   - global rules          -> ~/.claude/rules/
#   - output styles         -> ~/.claude/output-styles/
#   - project memory        -> ~/.claude/projects/<this repo's path key>/memory/
#   - settings (merged)     -> ~/.claude/settings.json (permissions, model, plugins; nothing is removed)
#   - project output style  -> .claude/settings.local.json (only when the file does not exist yet)
# The project's own rules, skills, agents and CLAUDE.md are in the repo and load by themselves.
# Run it again after a `git pull` that changed this folder. Opposite direction: export-claude-setup.sh.
set -eu
SETUP="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$SETUP/../.." && pwd)"
CLAUDE="$HOME/.claude"
# Claude Code keeps a project's memory in a folder named after the project's absolute path, with every
# character that is not a letter or digit written as "-" (/Users/koushik/Desktop/url-shortner
# -> -Users-koushik-Desktop-url-shortner).
KEY="$(echo "$ROOT" | sed 's/[^A-Za-z0-9]/-/g')"

mkdir -p "$CLAUDE/rules" "$CLAUDE/output-styles" "$CLAUDE/projects/$KEY/memory"
cp "$SETUP"/global/rules/*.md "$CLAUDE/rules/"
cp "$SETUP"/global/output-styles/*.md "$CLAUDE/output-styles/"
cp "$SETUP"/memory/*.md "$CLAUDE/projects/$KEY/memory/"

python3 - "$CLAUDE/settings.json" "$SETUP/global/settings.portable.json" <<'PY'
import json, os, sys

target, source = sys.argv[1], sys.argv[2]
current = json.load(open(target)) if os.path.exists(target) else {}
wanted = json.load(open(source))

def merge(into, new):
    for key, value in new.items():
        if isinstance(value, dict) and isinstance(into.get(key), dict):
            merge(into[key], value)
        elif isinstance(value, list) and isinstance(into.get(key), list):
            into[key] += [item for item in value if item not in into[key]]
        else:
            into[key] = value

merge(current, wanted)
json.dump(current, open(target, "w"), indent=2)
PY

LOCAL="$ROOT/.claude/settings.local.json"
[ -f "$LOCAL" ] || echo '{ "outputStyle": "Simple Technical" }' > "$LOCAL"

echo "Claude setup installed for $ROOT (memory key $KEY)."
echo "Start Claude Code in the repo. The plugins in settings.json (humanizer, mattpocock-skills, frontend-design)"
echo "are installed by Claude Code itself on first start; accept the prompt if it asks."
