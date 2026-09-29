#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

export SUPERLICITA_BIND="127.0.0.1"
export SUPERLICITA_API_PORT="18111"
export SUPERLICITA_WEB_PORT="13117"
export SUPERLICITA_MINIO_PORT="19002"
export SUPERLICITA_TWENTY_WRITE_ENABLED="false"

exec "$PROJECT_ROOT/scripts/compose-secure.sh" \
  -p superlicita-canary \
  up -d --no-deps --force-recreate --wait --wait-timeout 240 \
  api worker scheduler web
