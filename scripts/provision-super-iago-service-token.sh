#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKUP_ROOT="/root/vps-ops/backups/super-iago-escriba-cutover-20260903T2225"
VAULT_BACKUP="$BACKUP_ROOT/cofre.env.age.before"
ENV_BACKUP="$BACKUP_ROOT/escriba.env.age.before"
VAULT_TARGET="/root/digital-workers/mcp-rafa/cofre.env.age"
ENV_TARGET="/root/escriba-v2/.env"
EXPECTED_VAULT_SHA256="b372bc880337a1351dc8a7bceb7e6c99170c57e01493eb6d3911e0fb210857f3"
EXPECTED_ENV_BACKUP_SHA256="cd2a11890cf59fd1f41896d581029cfc482c6bc58e5663194931475cc691f387"
EXPECTED_ENV_PLAINTEXT_SHA256="ea27006ca68a7c0b721712fb86b54f5b6ab3effe1b49facdc3b8d241350b5275"
EXPECTED_OLD_NAMES_SHA256="a9be45cc56b47418dcfdaa20c5567c613faa2c49989125159ab49287cf34afef"
mutating="false"
CHECK_ONLY="false"

if [[ "${1:-}" == "--check-only" ]]; then
  CHECK_ONLY="true"
elif [[ "$#" -ne 0 ]]; then
  printf 'uso: %s [--check-only]\n' "$0" >&2
  exit 2
fi

exec 8>/run/lock/superlicita-secret-rotation.lock
flock -n 8 || { echo "vault_mutation_lock=busy" >&2; exit 1; }
exec 9>/run/lock/super-iago-service-token.lock
flock -n 9 || { echo "service_token_lock=busy" >&2; exit 1; }

restore_configs() {
  install -m 0600 "$VAULT_BACKUP" "$VAULT_TARGET"
  temp_file="$(mktemp -p /dev/shm escriba-env-rollback.XXXXXX)"
  chmod 0600 "$temp_file"
  if ! age -d -i /root/.config/age/keys.txt "$ENV_BACKUP" > "$temp_file"; then
    shred -u "$temp_file" 2>/dev/null || rm -f "$temp_file"
    return 1
  fi
  if ! install -m 0600 "$temp_file" "$ENV_TARGET"; then
    shred -u "$temp_file" 2>/dev/null || rm -f "$temp_file"
    return 1
  fi
  shred -u "$temp_file" 2>/dev/null || rm -f "$temp_file"
  [[ "$(sha256sum "$VAULT_TARGET" | awk '{print $1}')" == "$EXPECTED_VAULT_SHA256" ]]
  [[ "$(sha256sum "$ENV_TARGET" | awk '{print $1}')" == "$EXPECTED_ENV_PLAINTEXT_SHA256" ]]
}

rollback_on_failure() {
  status="$?"
  trap - EXIT
  if [[ "$status" -ne 0 && "$mutating" == "true" ]]; then
    if ! restore_configs; then
      echo "config_rollback=failed" >&2
      exit 70
    fi
    echo "config_rollback=passed" >&2
  fi
  exit "$status"
}
trap rollback_on_failure EXIT

printf '%s  %s\n' "$EXPECTED_VAULT_SHA256" "$VAULT_BACKUP" | sha256sum -c -
printf '%s  %s\n' "$EXPECTED_ENV_BACKUP_SHA256" "$ENV_BACKUP" | sha256sum -c -
[[ "$(age -d -i /root/.config/age/keys.txt "$ENV_BACKUP" | sha256sum | awk '{print $1}')" == "$EXPECTED_ENV_PLAINTEXT_SHA256" ]]

for target in "$VAULT_TARGET" "$ENV_TARGET"; do
  if [[ -L "$target" || ! -f "$target" ]]; then
    printf 'target=%s state=invalid\n' "$target" >&2
    exit 1
  fi
done
read -r vault_mode vault_uid vault_gid vault_type < <(stat -Lc '%a %u %g %F' "$VAULT_TARGET")
if [[ ! "$vault_mode" =~ ^(600|644)$ || "$vault_uid" != "0" || "$vault_gid" != "0" || "$vault_type" != "regular file" ]]; then
  echo "vault_target=invalid expected=root_regular" >&2
  exit 1
fi

read -r env_mode env_uid env_gid env_type < <(stat -Lc '%a %u %g %F' "$ENV_TARGET")
if [[ "$env_mode" != "600" || "$env_uid" != "0" || "$env_gid" != "0" || "$env_type" != "regular file" ]]; then
  echo "escriba_env=invalid expected=mode_600_owner_root_regular" >&2
  exit 1
fi

current_vault_sha256="$(sha256sum "$VAULT_TARGET" | awk '{print $1}')"
current_env_sha256="$(sha256sum "$ENV_TARGET" | awk '{print $1}')"
current_names="$(cofre | sed -nE 's/^(export[[:space:]]+)?([A-Za-z_][A-Za-z0-9_]*)=.*/\2/p')"
current_name_count="$(printf '%s\n' "$current_names" | sed '/^$/d' | wc -l)"
current_names_sha256="$(printf '%s\n' "$current_names" | sed '/^$/d' | LC_ALL=C sort | sha256sum | awk '{print $1}')"

if [[ "$current_vault_sha256" != "$EXPECTED_VAULT_SHA256" || \
      "$current_env_sha256" != "$EXPECTED_ENV_PLAINTEXT_SHA256" || \
      "$current_name_count" != "306" || \
      "$current_names_sha256" != "$EXPECTED_OLD_NAMES_SHA256" ]]; then
  echo "preflight=failed drifted=true mutation_started=false" >&2
  exit 1
fi

if printf '%s\n' "$current_names" | grep -qx SUPER_IAGO_SERVICE_TOKEN; then
  echo "service_token=already_present stop=true" >&2
  exit 1
fi

if [[ "$CHECK_ONLY" == "true" ]]; then
  echo "preflight=passed backups=verified targets=secure service_token=absent consumers_restarted=false"
  exit 0
fi

mutating="true"
SUPERLICITA_ROTATION_NAME=SUPER_IAGO_SERVICE_TOKEN \
SUPERLICITA_CREATE_MISSING=true \
EDITOR="$PROJECT_ROOT/scripts/rotate-superlicita-app-secret.py" \
  cofre --edit
cofre-lint

name_count="$(cofre | sed -nE 's/^(export[[:space:]]+)?([A-Za-z_][A-Za-z0-9_]*)=.*/\2/p' | wc -l)"
old_names_sha256="$(cofre | sed -nE 's/^(export[[:space:]]+)?([A-Za-z_][A-Za-z0-9_]*)=.*/\2/p' | grep -vx SUPER_IAGO_SERVICE_TOKEN | LC_ALL=C sort | sha256sum | awk '{print $1}')"
new_name_count="$(cofre | sed -nE 's/^(export[[:space:]]+)?([A-Za-z_][A-Za-z0-9_]*)=.*/\2/p' | grep -xc SUPER_IAGO_SERVICE_TOKEN)"
if [[ "$name_count" != "307" || "$old_names_sha256" != "$EXPECTED_OLD_NAMES_SHA256" || "$new_name_count" != "1" ]]; then
  echo "vault_name_expansion=invalid" >&2
  exit 1
fi

cofre | sed -n 's/^SUPER_IAGO_SERVICE_TOKEN=//p' | \
  "$PROJECT_ROOT/scripts/sync-super-iago-service-token.py" "$ENV_TARGET"
vault_token_sha256="$(cofre | sed -n 's/^SUPER_IAGO_SERVICE_TOKEN=//p' | sha256sum | awk '{print $1}')"
env_token_sha256="$(sed -n 's/^SUPER_IAGO_SERVICE_TOKEN=//p' "$ENV_TARGET" | sha256sum | awk '{print $1}')"
if [[ "$vault_token_sha256" != "$env_token_sha256" ]]; then
  echo "service_token_projection=mismatch" >&2
  exit 1
fi

trap - EXIT
printf 'service_token=provisioned vault_names=307 escriba_projection=verified consumers_restarted=false\n'
