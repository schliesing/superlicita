#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
EXPECTED_FINGERPRINT_FILE="/root/vps-ops/backups/superlicita-secret-rotation-20260903T2132/DB_FINGERPRINT.before"
VAULT_BACKUP="/root/vps-ops/backups/superlicita-secret-rotation-20260903T2132/cofre.env.age.before"
DB_BACKUP="/root/vps-ops/backups/superlicita-secret-rotation-20260903T2132/postgres.dump"
EXPECTED_VAULT_BACKUP_SHA256="6734bcb91e619acc010e8677307ddca5a09ece660c40046b2610f66a37712281"
EXPECTED_DB_BACKUP_SHA256="56155159728d3c401ee038385f9d86da6c10e16aa98b2bba191203d7f401cf3c"
EXPECTED_VAULT_NAME_COUNT="306"
EXPECTED_VAULT_NAMES_SHA256="a9be45cc56b47418dcfdaa20c5567c613faa2c49989125159ab49287cf34afef"
rotated="false"

exec 9>/run/lock/superlicita-secret-rotation.lock
flock -n 9 || { echo "rotation_lock=busy" >&2; exit 1; }

rollback_on_failure() {
  status="$?"
  trap - EXIT
  if [[ "$status" -ne 0 && "$rotated" == "true" ]]; then
    set +e
    "$PROJECT_ROOT/scripts/rollback-superlicita-app-secret.sh"
    rollback_status="$?"
    set -e
    if [[ "$rollback_status" -ne 0 ]]; then
      printf 'rollback=failed status=%s original_status=%s\n' "$rollback_status" "$status" >&2
      exit 70
    fi
  fi
  exit "$status"
}
trap rollback_on_failure EXIT

printf '%s  %s\n' "$EXPECTED_VAULT_BACKUP_SHA256" "$VAULT_BACKUP" | sha256sum -c -
printf '%s  %s\n' "$EXPECTED_DB_BACKUP_SHA256" "$DB_BACKUP" | sha256sum -c -
pg_restore --list "$DB_BACKUP" >/dev/null
test -s "$EXPECTED_FINGERPRINT_FILE"

expected_fingerprint="$(sed -n '1p' "$EXPECTED_FINGERPRINT_FILE")"
before_fingerprint="$("$PROJECT_ROOT/scripts/db-fingerprint.sh")"
if [[ "$before_fingerprint" != "$expected_fingerprint" ]]; then
  echo "database_fingerprint_before=drifted stop=true" >&2
  exit 1
fi

rotated="true"
EDITOR="$PROJECT_ROOT/scripts/rotate-superlicita-app-secret.py" cofre --edit
cofre-lint
name_count="$(cofre | sed -nE 's/^(export[[:space:]]+)?([A-Za-z_][A-Za-z0-9_]*)=.*/\2/p' | wc -l)"
names_sha256="$(cofre | sed -nE 's/^(export[[:space:]]+)?([A-Za-z_][A-Za-z0-9_]*)=.*/\2/p' | LC_ALL=C sort | sha256sum | awk '{print $1}')"
if [[ "$name_count" != "$EXPECTED_VAULT_NAME_COUNT" || "$names_sha256" != "$EXPECTED_VAULT_NAMES_SHA256" ]]; then
  printf 'vault_name_fingerprint=mismatch rollback=true\n' >&2
  exit 1
fi

"$PROJECT_ROOT/scripts/recreate-canary-app.sh"
"$PROJECT_ROOT/scripts/canary-internal-auth.sh"
"$PROJECT_ROOT/scripts/canary-tts-docker-bridge.sh"
"$PROJECT_ROOT/scripts/canary-compose-state.sh"

after_fingerprint="$("$PROJECT_ROOT/scripts/db-fingerprint.sh")"
if [[ "$after_fingerprint" != "$expected_fingerprint" ]]; then
  echo "database_fingerprint_after=drifted rollback=true" >&2
  exit 1
fi

trap - EXIT
printf 'secret_rotated=true vault_names=306 database_unchanged=true canaries=passed\n'
