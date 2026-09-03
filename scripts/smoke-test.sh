#!/bin/sh
set -eu

: "${APP_SECRET:?APP_SECRET precisa estar definido}"
base_url="${LICITACORE_URL:-http://127.0.0.1:8000}"

curl --fail --silent --show-error \
  -H "X-Internal-Token: ${APP_SECRET}" \
  "${base_url}/api/v1/health"
curl --fail --silent --show-error \
  -H "X-Internal-Token: ${APP_SECRET}" \
  "${base_url}/api/v1/sources" >/dev/null

