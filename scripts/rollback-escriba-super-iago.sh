#!/usr/bin/env bash
set -euo pipefail

COMPOSE_ROOT="/root/escriba-v2"
SERVICE="escriba-api"
CONTAINER="escriba-v2-escriba-api-1"
ROLLBACK_IMAGE="escriba-v2:rollback-superiago-20260903"
EXPECTED_ROLLBACK_ID="sha256:a446bc42aa3bf8459ed2e32e3812b935c7984d7425dff3de173b10fa4c795675"

if [[ "${ESCRIBA_DEPLOY_LOCK_HELD:-false}" != "true" ]]; then
  exec 9>/run/lock/escriba-super-iago-deploy.lock
  flock -n 9 || { echo "deploy_lock=busy" >&2; exit 1; }
fi

[[ "$(docker image inspect -f '{{.Id}}' "$ROLLBACK_IMAGE")" == "$EXPECTED_ROLLBACK_ID" ]]
docker tag "$ROLLBACK_IMAGE" escriba-v2:latest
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
[[ "$(docker inspect -f '{{.Image}}' "$CONTAINER")" == "$EXPECTED_ROLLBACK_ID" ]]
[[ "$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}' "$CONTAINER")" == "healthy" ]]
[[ "$(docker port "$CONTAINER" 8090/tcp)" == "127.0.0.1:8090" ]]
curl -fsS http://127.0.0.1:8090/health >/dev/null
[[ "$(sqlite3 "$COMPOSE_ROOT/data/escriba.db" 'PRAGMA integrity_check;')" == "ok" ]]
bordo log --autor codex --projeto escriba-v2 --tipo fix \
  "Rollback do deploy Super-Iago aplicado; imagem a446bc4 restaurada e API saudável em loopback 8090"
echo "rollback=passed image=$EXPECTED_ROLLBACK_ID health=healthy bind=loopback sqlite=ok"
