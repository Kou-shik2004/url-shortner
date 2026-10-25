#!/usr/bin/env bash
# Smoke test of a running site, through its public address (ticket 13).
#   scripts/smoke.sh https://<your-project>.vercel.app       # the live site
#   scripts/smoke.sh http://localhost:5173                   # the dev stack (Vite proxy)
# Makes one Account (smoke-<time>@example.com), one Short Link and logs out. Uses 1 of the 3
# sign-ups a minute that one IP may make, so wait a minute before running it twice.
# Set DOCS_HIDDEN=1 to also check that Swagger is off (production); the dev stack shows it.
# Set ORIGIN_URL to the backend's own address to also check it straight (Swagger 404 with
# DOCS_HIDDEN=1, and a request without the proxy secret is refused with 403: the origin lock,
# ADR 0004). The dev stack has no secret, so do not set ORIGIN_URL there.
# Every short_url must start with the site address; the dev stack's short_url points at the API,
# so run it there with SHORT_URL_PREFIX=http://localhost:8000/api/v1/urls
set -u

BASE="${1:?usage: scripts/smoke.sh <site address, no trailing slash>}"
BASE="${BASE%/}"
PREFIX="${SHORT_URL_PREFIX:-$BASE}"
JAR="$(mktemp)"
trap 'rm -f "$JAR"' EXIT
EMAIL="smoke-$(date +%s)@example.com"
PASSWORD="correct-horse-battery"
failed=0

# check <what> <expected status> <actual status>
check() {
  if [ "$2" = "$3" ]; then echo "ok    $1 ($3)"; else echo "FAIL  $1: expected $2, got $3"; failed=1; fi
}
# status <curl args...>: only the HTTP status
status() { curl -s -o /dev/null -w "%{http_code}" "$@"; }
# json <field> reads one top-level field of a JSON body on stdin
json() { python3 -c "import json,sys; print(json.load(sys.stdin)['$1'])"; }

# A free API that has slept answers the first request after about a minute, or with a gateway
# error while it wakes. Ask up to 3 times, each waiting up to 2 minutes, before judging it.
for _ in 1 2 3; do
  [ "$(status --max-time 120 "$BASE/api/v1/health")" = 200 ] && break
done

check "health" 200 "$(status "$BASE/api/v1/health")"

# A destination that is not this service's own address. example.com is only redirected to, never opened.
created="$(curl -s -w "\n%{http_code}" -X POST "$BASE/api/v1/urls" \
  -H "Content-Type: application/json" -d '{"url": "https://example.com/smoke"}')"
check "shorten without an account" 201 "$(echo "$created" | tail -n1)"
short_url="$(echo "$created" | sed '$d' | json short_url)"
echo "      short_url: $short_url"
case "$short_url" in "$PREFIX"/*) echo "ok    short_url starts with $PREFIX" ;;
  *) echo "FAIL  short_url does not start with $PREFIX"; failed=1 ;; esac

check "open the Short Link" 302 "$(status "$short_url")"
echo "      redirects to: $(curl -s -o /dev/null -w "%{redirect_url}" "$short_url")"
check "an unknown Short Link" 404 "$(status "$BASE/zzzzzzz")"

credentials="{\"email\": \"$EMAIL\", \"password\": \"$PASSWORD\"}"
check "sign up" 201 "$(status -c "$JAR" -X POST "$BASE/api/v1/auth/signup" \
  -H "Content-Type: application/json" -d "$credentials")"
login="$(curl -s -c "$JAR" -w "\n%{http_code}" -X POST "$BASE/api/v1/auth/login" \
  --data-urlencode "username=$EMAIL" --data-urlencode "password=$PASSWORD")"
check "log in" 200 "$(echo "$login" | tail -n1)"
token="$(echo "$login" | sed '$d' | json access_token)"
check "who am I" 200 "$(status "$BASE/api/v1/auth/me" -H "Authorization: Bearer $token")"
# The refresh cookie only travels back if it is first-party and was accepted by the client.
check "refresh with the cookie" 200 "$(status -b "$JAR" -c "$JAR" -X POST "$BASE/api/v1/auth/refresh")"
check "refresh without a cookie" 401 "$(status -X POST "$BASE/api/v1/auth/refresh")"
check "log out" 204 "$(status -b "$JAR" -c "$JAR" -X POST "$BASE/api/v1/auth/logout")"
check "refresh after log out" 401 "$(status -b "$JAR" -X POST "$BASE/api/v1/auth/refresh")"

if [ "${DOCS_HIDDEN:-}" = "1" ]; then
  # Through the site, /docs and /openapi.json fall through to the app, which answers 200 with its
  # own page. What matters is that the answer is not Swagger.
  if curl -s "$BASE/openapi.json" | grep -q '"openapi"'; then
    echo "FAIL  $BASE/openapi.json serves the API description"; failed=1
  else echo "ok    $BASE/openapi.json is not the API description"; fi
  if curl -s "$BASE/docs" | grep -qi 'swagger'; then
    echo "FAIL  $BASE/docs serves Swagger"; failed=1
  else echo "ok    $BASE/docs is not Swagger"; fi
fi

# ORIGIN_URL: the backend's own address (the Render one). Checked straight, not through the site.
if [ -n "${ORIGIN_URL:-}" ]; then
  ORIGIN_URL="${ORIGIN_URL%/}"
  if [ "${DOCS_HIDDEN:-}" = "1" ]; then
    check "backend /docs is hidden" 404 "$(status "$ORIGIN_URL/docs")"
    check "backend /openapi.json is hidden" 404 "$(status "$ORIGIN_URL/openapi.json")"
  fi
  # Straight to the backend, without the secret that Vercel adds: refused. Without this lock a
  # request sent to the Render address skips the per-IP limits (its connecting address varies).
  # A made-up X-Forwarded-For does not help: it counts only with the secret.
  direct="$(status -X POST -H "Content-Type: application/json" -H "X-Forwarded-For: 203.0.113.9" \
    -d '{"url": "https://example.com/direct"}' "$ORIGIN_URL/api/v1/urls")"
  check "straight to the backend without the secret is refused" 403 "$direct"
  # The host's own health probe carries no secret, so health stays open.
  check "backend health stays open for the host's probe" 200 "$(status "$ORIGIN_URL/api/v1/health")"
fi

[ "$failed" = 0 ] && echo "All checks passed." || { echo "Some checks failed."; exit 1; }
