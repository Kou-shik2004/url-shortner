#!/usr/bin/env bash
# Copies the numbers of the load runs from load/results/ (not tracked, it is large) into
# docs/load-results/<label>/ (tracked), so a commit carries them to the other machine.
#   load/archive.sh lenovo-ubuntu-2026-10-25
# Kept: the k6 summary (JSON and text), the server samples (CSV), the failure events and the click check.
# Not kept by default: the HTML reports (about 170 KB each; KEEP_REPORTS=1 keeps them) and codes.txt
# (load/seed.sh makes it again).
set -eu
cd "$(dirname "$0")/.."
LABEL="${1:?usage: load/archive.sh <label>, for example lenovo-ubuntu-2026-10-25}"
DEST="docs/load-results/$LABEL"
mkdir -p "$DEST"
cp load/results/*-summary.json load/results/*-server.csv "$DEST"/
for f in load/results/*.txt load/results/*-events.csv load/results/*-clicks.txt; do
  [ -e "$f" ] && [ "$(basename "$f")" != codes.txt ] && cp "$f" "$DEST"/
done
if [ "${KEEP_REPORTS:-}" = 1 ]; then cp load/results/*-report.html "$DEST"/; fi
echo "archived $(ls "$DEST" | wc -l | tr -d ' ') files in $DEST"
