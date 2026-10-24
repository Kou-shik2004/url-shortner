#!/usr/bin/env bash
# Runs one load test against the load stack and keeps the numbers.
#   load/run.sh redirect|shorten|mixed
# Settings (environment variables):
#   RATES          requests per second, comma separated (redirect, shorten); HOLD_SECONDS: how long each lasts
#   READ_RATE      reads per second of the mixed test (writes are a hundredth of it)
#   API_WORKERS    Uvicorn processes in the API, and the CPUs it may use (default 4)
#   TRAFFIC        redirect/mixed: hot (every redirect a cache hit, default) or cold (every redirect a cache miss)
#   LINKS          Short Links to seed in Postgres (default 1,000,000, load/seed.sh)
#   UNKNOWN_SHARE  share of redirect requests for a code that does not exist (default 0.02)
#   SAMPLER=0      do not run load/sample.sh (it runs `docker stats` every 5 s, which costs CPU; this shows
#                  whether the sampling disturbs the numbers)
#   CLICK_CHECK=1  redirect/mixed: empty the general Redis first, and after the run check that the Click
#                  counts the app stored equal the redirects k6 got (flush included)
#   FAIL=cache-cold|redis-down, FAIL_AFTER=<seconds, default 60>
#                  empty the cache Redis, or stop the general Redis for FAIL_FOR seconds (default 60),
#                  that long after k6 starts
# See docs/load-testing.md.
set -eu
cd "$(dirname "$0")/.."
TEST="${1:?usage: load/run.sh redirect|shorten|mixed}"
[ -f "load/$TEST.js" ] || { echo "no load/$TEST.js"; exit 1; }
NAME="$TEST-${TRAFFIC:-hot}-w${API_WORKERS:-4}-$(date +%H%M%S)"
COMPOSE=(docker compose -p shorty-load -f docker-compose.yml -f docker-compose.load.yml)
OUT="load/results/$NAME"

"${COMPOSE[@]}" up -d --build --force-recreate api >/dev/null
echo "waiting for the API..."
for _ in $(seq 1 60); do curl -sf localhost:8001/api/v1/health >/dev/null && break; sleep 1; done
curl -sf localhost:8001/api/v1/health >/dev/null || { echo "the API did not start"; exit 1; }

# Every run starts with a cold redirect cache, so runs can be compared. Redirects fill it as they go.
"${COMPOSE[@]}" exec -T redis-cache redis-cli flushall >/dev/null
[ "$TEST" = shorten ] || load/seed.sh
if [ "${CLICK_CHECK:-}" = 1 ]; then
  # Pending counts of links that no longer exist would be thrown away by the next flush and look like
  # lost Clicks; the general Redis holds only rate limits, refresh tokens and Click counts here.
  "${COMPOSE[@]}" exec -T redis redis-cli flushall >/dev/null
  CLICKS_BEFORE="$(load/clicks.sh)"
fi

if [ "${SAMPLER:-1}" = 1 ]; then
  load/sample.sh "$OUT-server.csv" 5 &
  SAMPLER_PID=$!
  trap 'kill $SAMPLER_PID 2>/dev/null || true' EXIT
fi

# A failure is injected while k6 runs; the time of each step is kept next to the server numbers.
event() { echo "$(date +%s),$1" >> "$OUT-events.csv"; }
case "${FAIL:-}" in
  cache-cold)
    (sleep "${FAIL_AFTER:-60}"; "${COMPOSE[@]}" exec -T redis-cache redis-cli flushall >/dev/null; event "cache emptied") &
    FAILER=$!
    ;;
  redis-down)
    (sleep "${FAIL_AFTER:-60}"; event "general Redis stopped"; "${COMPOSE[@]}" stop redis >/dev/null
     sleep "${FAIL_FOR:-60}"; "${COMPOSE[@]}" start redis >/dev/null; event "general Redis started") &
    FAILER=$!
    ;;
esac

# The k6 dashboard is live at http://localhost:5665 while the test runs; its report is kept as HTML.
docker run --rm --network shorty-load_default -p 127.0.0.1:5665:5665 -v "$PWD/load:/load" \
  -e BASE_URL=http://api:8000 -e K6_WEB_DASHBOARD=true -e K6_WEB_DASHBOARD_EXPORT="/load/results/$NAME-report.html" \
  -e RATES="${RATES:-}" -e HOLD_SECONDS="${HOLD_SECONDS:-}" -e READ_RATE="${READ_RATE:-}" -e UNKNOWN_SHARE="${UNKNOWN_SHARE:-}" -e TRAFFIC="${TRAFFIC:-}" \
  grafana/k6 run --quiet "/load/$TEST.js" | tee "$OUT.txt" || true
# The injected failure must have finished (Redis started again) before the stack is used further.
[ -z "${FAILER:-}" ] || wait "$FAILER" || true

mv "load/results/$TEST-summary.json" "$OUT-summary.json" 2>/dev/null || true

if [ "${CLICK_CHECK:-}" = 1 ]; then
  EXPECTED="$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['metrics']['redirects_302']['values']['count'])" "$OUT-summary.json")"
  # Wait for the last Clicks to be counted, then once more past a flush (every 60 s, ADR 0001): the total
  # must be the same before and after the flush moves pending counts into Postgres.
  sleep 5; FIRST=$(( $(load/clicks.sh) - CLICKS_BEFORE ))
  sleep 70; SECOND=$(( $(load/clicks.sh) - CLICKS_BEFORE ))
  verdict=FAIL; [ "$FIRST" = "$EXPECTED" ] && [ "$SECOND" = "$EXPECTED" ] && verdict=PASS
  echo "click check $verdict: redirects k6 got $EXPECTED, Click counts stored +$FIRST (before flush), +$SECOND (after flush)" | tee "$OUT-clicks.txt"
fi
echo "results: $OUT-*"
