#!/usr/bin/env bash
# Makes sure the load stack's Postgres holds LINKS seeded Short Links (default 1,000,000) and writes
# their codes, most popular first, to load/results/codes.txt for the k6 tests. Safe to run again: it
# only inserts when fewer links exist. Used by load/run.sh; see docs/load-testing.md.
#   LINKS=1000000 load/seed.sh
set -eu
cd "$(dirname "$0")/.."
LINKS="${LINKS:-1000000}"
PSQL=(docker compose -p shorty-load -f docker-compose.yml -f docker-compose.load.yml exec -T postgres psql -U shortener -d url_shortener -v ON_ERROR_STOP=1)
SEEDED="destination_url like 'https://example.com/load-seed/%'"

have="$("${PSQL[@]}" -Atc "select count(*) from link where $SEEDED")"
if [ "$have" -lt "$LINKS" ]; then
  echo "seeding $LINKS links (have $have)..."
  "${PSQL[@]}" -v links="$LINKS" < load/seed.sql
  "${PSQL[@]}" -qc "analyze link"
fi
# Link number 1 is the most popular (load/redirect.js picks low positions most often).
mkdir -p load/results
"${PSQL[@]}" -Atc "select short_code from link where $SEEDED order by split_part(destination_url, '/', 5)::int limit $LINKS" \
  > load/results/codes.txt
echo "codes: $(wc -l < load/results/codes.txt | tr -d ' ') in load/results/codes.txt"
