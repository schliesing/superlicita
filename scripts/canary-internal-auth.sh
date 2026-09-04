#!/usr/bin/env bash
set -euo pipefail

CONTAINER="${SUPERLICITA_CANARY_CONTAINER:-superlicita-canary-api-1}"
timeout 30 docker exec -i "$CONTAINER" python - <<'PY'
import os

import httpx

base = "http://127.0.0.1:8000/api/v1"
with httpx.Client(timeout=10.0) as client:
    valid = client.get(
        f"{base}/health",
        headers={"X-Internal-Token": os.environ["APP_SECRET"]},
    )
    invalid = client.get(
        f"{base}/health",
        headers={"X-Internal-Token": "invalid-canary-token"},
    )
assert valid.status_code == 200, valid.status_code
assert invalid.status_code == 401, invalid.status_code
print("internal_auth_valid=200 internal_auth_invalid=401 secret_not_printed=true")
PY
