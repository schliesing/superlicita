#!/usr/bin/env bash
set -euo pipefail

COMPOSE_ROOT="/root/escriba-v2"
SERVICE="escriba-api"
CONTAINER="escriba-v2-escriba-api-1"
CANDIDATE_IMAGE="escriba-v2:super-iago-9fc07c2"
EXPECTED_CANDIDATE_ID="sha256:342884147edc41a08ac656972fd7482bc1c004b02e05e48883fe83c983132f74"
EXPECTED_CURRENT_ID="sha256:a446bc42aa3bf8459ed2e32e3812b935c7984d7425dff3de173b10fa4c795675"
CHECKER="/root/Superlicita/scripts/check-escriba-super-iago-canary.py"
ROLLBACK="/root/Superlicita/scripts/rollback-escriba-super-iago.sh"
mutating="false"

exec 9>/run/lock/escriba-super-iago-deploy.lock
flock -n 9 || { echo "deploy_lock=busy" >&2; exit 1; }

rollback_on_failure() {
  status="$?"
  trap - EXIT
  if [[ "$status" -ne 0 && "$mutating" == "true" ]]; then
    if ! ESCRIBA_DEPLOY_LOCK_HELD=true "$ROLLBACK"; then
      echo "deploy_rollback=failed" >&2
      exit 70
    fi
    echo "deploy_rollback=passed" >&2
  fi
  exit "$status"
}
trap rollback_on_failure EXIT

[[ -x "$CHECKER" && -x "$ROLLBACK" ]]
[[ "$(docker inspect -f '{{.Image}}' "$CONTAINER")" == "$EXPECTED_CURRENT_ID" ]]
[[ "$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}' "$CONTAINER")" == "healthy" ]]
[[ "$(docker port "$CONTAINER" 8090/tcp)" == "127.0.0.1:8090" ]]
[[ "$(sqlite3 "$COMPOSE_ROOT/data/escriba.db" 'PRAGMA integrity_check;')" == "ok" ]]
candidate_id="$(docker image inspect -f '{{.Id}}' "$CANDIDATE_IMAGE")"
[[ "$candidate_id" == "$EXPECTED_CANDIDATE_ID" && "$candidate_id" != "$EXPECTED_CURRENT_ID" ]]

mutating="true"
docker tag "$CANDIDATE_IMAGE" escriba-v2:latest
docker compose --project-directory "$COMPOSE_ROOT" \
  -f "$COMPOSE_ROOT/docker-compose.yml" \
  up -d --no-build --force-recreate --no-deps "$SERVICE"

for _ in $(seq 1 45); do
  state="$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}' "$CONTAINER")"
  if [[ "$state" == "healthy" ]]; then
    break
  fi
  sleep 2
done
[[ "$(docker inspect -f '{{.Image}}' "$CONTAINER")" == "$candidate_id" ]]
[[ "$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}' "$CONTAINER")" == "healthy" ]]
[[ "$(docker port "$CONTAINER" 8090/tcp)" == "127.0.0.1:8090" ]]
curl -fsS http://127.0.0.1:8090/health >/dev/null
cofre | sed -n 's/^SUPER_IAGO_SERVICE_TOKEN=//p' | \
  "$CHECKER" --base-url http://127.0.0.1:8090
[[ "$(sqlite3 "$COMPOSE_ROOT/data/escriba.db" 'PRAGMA integrity_check;')" == "ok" ]]

trap - EXIT
bordo log --autor codex --projeto escriba-v2 --tipo deploy \
  "Deploy da ponte Super-Iago aplicado; imagem 9fc07c2, API saudável em loopback 8090 e conversões reais validadas"
echo "deploy=passed image=$candidate_id health=healthy bind=loopback bridge=passed"
