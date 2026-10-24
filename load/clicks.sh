#!/usr/bin/env bash
# Prints the total Click count of the load stack: the counts already flushed into Postgres plus the
# pending counts still in the general Redis (ADR 0001). While no flush is half done, the total only
# changes when a Visitor is redirected, so (total after) - (total before) must equal the number of
# redirects. Used by load/run.sh with CLICK_CHECK=1.
set -eu
cd "$(dirname "$0")/.."
C=(docker compose -p shorty-load -f docker-compose.yml -f docker-compose.load.yml)
flushed="$("${C[@]}" exec -T postgres psql -U shortener -d url_shortener -Atc "select coalesce(sum(click_count), 0) from link")"
pending="$("${C[@]}" exec -T redis redis-cli --eval /dev/stdin <<'LUA' | tr -d '\r'
local total, cursor = 0, "0"
repeat
  local r = redis.call("SCAN", cursor, "MATCH", "clicks:*", "COUNT", 1000)
  cursor = r[1]
  for _, key in ipairs(r[2]) do total = total + tonumber(redis.call("GET", key) or 0) end
until cursor == "0"
return total
LUA
)"
echo $((flushed + pending))
