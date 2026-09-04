#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKUP_ROOT="/root/vps-ops/backups/superlicita-secret-rotation-20260903T2132"
VAULT_BACKUP="$BACKUP_ROOT/cofre.env.age.before"
VAULT_TARGET="/root/digital-workers/mcp-rafa/cofre.env.age"
DB_BACKUP="$BACKUP_ROOT/postgres.dump"
DB_FINGERPRINT="$BACKUP_ROOT/DB_FINGERPRINT.before"
EXPECTED_VAULT_SHA256="6734bcb91e619acc010e8677307ddca5a09ece660c40046b2610f66a37712281"
EXPECTED_DB_SHA256="56155159728d3c401ee038385f9d86da6c10e16aa98b2bba191203d7f401cf3c"
EXPECTED_VAULT_NAME_COUNT="306"
EXPECTED_VAULT_NAMES_SHA256="a9be45cc56b47418dcfdaa20c5567c613faa2c49989125159ab49287cf34afef"
RESTORE_DATABASE="false"
DB_CONTAINER="superlicita-canary-db-1"

LOCK_PATH="/run/lock/superlicita-secret-rotation.lock"
if [[ -e "/proc/$$/fd/9" && "$(readlink -f "/proc/$$/fd/9")" == "$LOCK_PATH" ]]; then
  flock -n 9 || { echo "rotation_lock=busy" >&2; exit 1; }
else
  exec 9>"$LOCK_PATH"
  flock -n 9 || { echo "rotation_lock=busy" >&2; exit 1; }
fi

if [[ "${1:-}" == "--restore-database" ]]; then
  RESTORE_DATABASE="true"
elif [[ "$#" -ne 0 ]]; then
  printf 'uso: %s [--restore-database]\n' "$0" >&2
  exit 2
fi

printf '%s  %s\n' "$EXPECTED_VAULT_SHA256" "$VAULT_BACKUP" | sha256sum -c -
printf '%s  %s\n' "$EXPECTED_DB_SHA256" "$DB_BACKUP" | sha256sum -c -
test -s "$DB_FINGERPRINT"

if [[ -L "$VAULT_TARGET" || ! -f "$VAULT_TARGET" ]]; then
  printf 'vault_target=invalid expected=regular_file\n' >&2
  exit 1
fi
read -r vault_mode vault_uid vault_gid vault_type < <(stat -Lc '%a %u %g %F' "$VAULT_TARGET")
if [[ ! "$vault_mode" =~ ^(600|644)$ || "$vault_uid" != "0" || "$vault_gid" != "0" || "$vault_type" != "regular file" ]]; then
  printf 'vault_target=invalid expected=mode_600_or_644_owner_root_regular\n' >&2
  exit 1
fi

install -m 0600 "$VAULT_BACKUP" "$VAULT_TARGET"
cofre-lint

name_count="$(cofre | sed -nE 's/^(export[[:space:]]+)?([A-Za-z_][A-Za-z0-9_]*)=.*/\2/p' | wc -l)"
names_sha256="$(cofre | sed -nE 's/^(export[[:space:]]+)?([A-Za-z_][A-Za-z0-9_]*)=.*/\2/p' | LC_ALL=C sort | sha256sum | awk '{print $1}')"
if [[ "$name_count" != "$EXPECTED_VAULT_NAME_COUNT" || "$names_sha256" != "$EXPECTED_VAULT_NAMES_SHA256" ]]; then
  printf 'vault_name_fingerprint=mismatch rollback_aborted=true\n' >&2
  exit 1
fi

"$PROJECT_ROOT/scripts/recreate-canary-app.sh"
"$PROJECT_ROOT/scripts/canary-internal-auth.sh"
"$PROJECT_ROOT/scripts/canary-tts-docker-bridge.sh"
"$PROJECT_ROOT/scripts/canary-compose-state.sh"

current_fingerprint="$(SUPERLICITA_DB_CONTAINER="$DB_CONTAINER" "$PROJECT_ROOT/scripts/db-fingerprint.sh")"
expected_fingerprint="$(sed -n '1p' "$DB_FINGERPRINT")"
if [[ "$current_fingerprint" != "$expected_fingerprint" ]]; then
  if [[ "$RESTORE_DATABASE" != "true" ]]; then
    printf 'database_fingerprint_mismatch=true action=%s --restore-database\n' "$0" >&2
    exit 3
  fi
  timeout 120 docker exec -i "$DB_CONTAINER" \
    pg_restore --clean --if-exists --no-owner --no-privileges \
    -U licita -d licita < "$DB_BACKUP"
  restored_fingerprint="$(SUPERLICITA_DB_CONTAINER="$DB_CONTAINER" "$PROJECT_ROOT/scripts/db-fingerprint.sh")"
  if [[ "$restored_fingerprint" != "$expected_fingerprint" ]]; then
    printf 'database_restore_verification=failed\n' >&2
    exit 1
  fi
fi

printf 'vault_restored=true vault_names=306 app_recreated=true canaries=passed\n'
