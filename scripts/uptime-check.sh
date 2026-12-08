#!/usr/bin/env bash
#
# Uptime probe: the API's /health plus one real user-facing page.
#
# Sentry reports a request that failed inside the app. It does not notice that
# the process is down, Mongo is unreachable, or the browser pool is wedged, so
# this probe is deliberately external and dumb.
#
# Required:  API_BASE   e.g. https://api.example.com
# Optional:  WEB_BASE   e.g. https://example.com (the public site)
#            ALERT_WEBHOOK_URL  Slack/Discord-style {"text": ...} endpoint
#            TIMEOUT    seconds per request, default 10
#
# Cron every minute; cron mails any non-empty output as the alert channel:
#   MAILTO=ops@example.com
#   * * * * * API_BASE=https://api.example.com WEB_BASE=https://example.com \
#       /opt/proofwright/scripts/uptime-check.sh
#
# Exit status: 0 when every probe passed, 1 otherwise.
set -uo pipefail

: "${API_BASE:?API_BASE must be set, e.g. https://api.example.com}"

WEB_BASE="${WEB_BASE:-}"
ALERT_WEBHOOK_URL="${ALERT_WEBHOOK_URL:-}"
TIMEOUT="${TIMEOUT:-10}"

failures=()

health_raw="$(curl -sS --max-time "$TIMEOUT" -w '\n%{http_code}' "${API_BASE%/}/health" 2>&1)" \
  || health_raw=$'curl failed\n000'
health_status="${health_raw##*$'\n'}"
health_json="${health_raw%$'\n'*}"

if [ "$health_status" != "200" ]; then
  failures+=("health: HTTP ${health_status} from ${API_BASE%/}/health")
elif ! printf '%s' "$health_json" | grep -q '"status": *"ok"'; then
  failures+=("health: 200 but status is not ok (${health_json})")
elif printf '%s' "$health_json" | grep -q '"playwright": *false'; then
  failures+=("health: Chromium/Playwright failed to start (${health_json})")
fi

if [ -n "$WEB_BASE" ]; then
  web_status="$(curl -sS -o /dev/null --max-time "$TIMEOUT" -w '%{http_code}' \
    "${WEB_BASE%/}/" 2>/dev/null || echo 000)"
  [ "$web_status" = "200" ] || failures+=("web: HTTP ${web_status} from ${WEB_BASE%/}/")
fi

if [ "${#failures[@]}" -eq 0 ]; then
  echo "[ok] $(date -u +%Y-%m-%dT%H:%M:%SZ) api and web reachable"
  exit 0
fi

message="$(printf '%s; ' "${failures[@]}")"
echo "[fail] $(date -u +%Y-%m-%dT%H:%M:%SZ) ${message}"

if [ -n "$ALERT_WEBHOOK_URL" ]; then
  payload="$(printf '%s' "$message" | tr -d '"' | tr -d '\\')"
  curl -fsS --max-time "$TIMEOUT" -X POST \
    -H 'Content-Type: application/json' \
    -d "{\"text\":\"Proofwright down: ${payload}\"}" \
    "$ALERT_WEBHOOK_URL" >/dev/null || echo "[warn] alert webhook failed"
fi

exit 1
