#!/usr/bin/env bash
# Opposite of install-claude-setup.sh: copies the global rules, output styles and this project's memory
# from ~/.claude into this folder, so a commit carries them to the other machine. Run it on the machine
# where the memory changed, then commit the result. settings.portable.json is edited by hand: the real
# settings.json also holds personal and machine-only values (theme, voice, prompts) that must not travel.
set -eu
SETUP="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$SETUP/../.." && pwd)"
CLAUDE="$HOME/.claude"
KEY="$(echo "$ROOT" | sed 's/[^A-Za-z0-9]/-/g')"

cp "$CLAUDE"/rules/*.md "$SETUP/global/rules/"
cp "$CLAUDE"/output-styles/*.md "$SETUP/global/output-styles/"
cp "$CLAUDE/projects/$KEY"/memory/*.md "$SETUP/memory/"
echo "exported to $SETUP; review with git status, then commit."
