#!/usr/bin/env bash
set -euo pipefail

SOURCE_ROOT="/root/worktrees/escriba-super-iago-deploy-20260904"
EXPECTED_SOURCE_SHA="f7a775e48e520d8414cad3f5da5f019e176fa071"
CANDIDATE_IMAGE="escriba-v2:super-iago-f7a775e"
CANARY_NAME="escriba-super-iago-canary-f7a775e"
CANARY_PORT="18095"
CHECKER="/root/Superlicita/scripts/check-escriba-super-iago-canary.py"
created="false"
env_file=""

cleanup() {
  status="$?"
  trap - EXIT
  if [[ "$created" == "true" ]]; then
    docker rm -f "$CANARY_NAME" >/dev/null 2>&1 || true
  fi
  if [[ -n "$env_file" && -f "$env_file" ]]; then
    shred -u "$env_file" 2>/dev/null || rm -f "$env_file"
  fi
  exit "$status"
}
trap cleanup EXIT

[[ "$(git -C "$SOURCE_ROOT" rev-parse HEAD)" == "$EXPECTED_SOURCE_SHA" ]]
[[ -x "$CHECKER" ]]
if docker container inspect "$CANARY_NAME" >/dev/null 2>&1; then
  echo "canary_name=occupied stop=true" >&2
  exit 1
fi
if ss -ltnH "( sport = :$CANARY_PORT )" | grep -q .; then
  echo "canary_port=occupied stop=true" >&2
  exit 1
fi

docker build --tag "$CANDIDATE_IMAGE" "$SOURCE_ROOT"
docker run --rm --entrypoint sh "$CANDIDATE_IMAGE" -c \
  'command -v libreoffice >/dev/null && command -v tesseract >/dev/null && command -v pdftoppm >/dev/null'

env_file="$(mktemp -p /dev/shm escriba-super-iago-canary.XXXXXX)"
chmod 0600 "$env_file"
printf 'ESCRIBA_PDF_ENGINE=local\n' > "$env_file"
cofre | sed -n 's/^SUPER_IAGO_SERVICE_TOKEN=/SUPER_IAGO_SERVICE_TOKEN=/p' >> "$env_file"
if [[ "$(grep -c '^SUPER_IAGO_SERVICE_TOKEN=.' "$env_file")" != "1" ]]; then
  echo "canary_token=invalid stop=true" >&2
  exit 1
fi

docker run --rm --detach \
  --name "$CANARY_NAME" \
  --label superlicita.canary=escriba-super-iago \
  --env-file "$env_file" \
  --publish "127.0.0.1:$CANARY_PORT:8090" \
  --read-only \
  --tmpfs /tmp:rw,noexec,nosuid,size=128m,uid=10001,gid=10001 \
  --tmpfs /app/data:rw,noexec,nosuid,size=128m,uid=10001,gid=10001 \
  --tmpfs /app/uploads:rw,noexec,nosuid,size=128m,uid=10001,gid=10001 \
  --tmpfs /app/logs:rw,noexec,nosuid,size=64m,uid=10001,gid=10001 \
  --cpus 2 \
  --memory 2g \
  --pids-limit 256 \
  --cap-drop ALL \
  --security-opt no-new-privileges:true \
  "$CANDIDATE_IMAGE" >/dev/null
created="true"

for _ in $(seq 1 45); do
  if curl -fsS "http://127.0.0.1:$CANARY_PORT/health" >/dev/null; then
    break
  fi
  sleep 2
done
curl -fsS "http://127.0.0.1:$CANARY_PORT/health" >/dev/null

sed -n 's/^SUPER_IAGO_SERVICE_TOKEN=//p' "$env_file" | \
  "$CHECKER" --base-url "http://127.0.0.1:$CANARY_PORT"

docker stop --time 20 "$CANARY_NAME" >/dev/null
created="false"
for _ in $(seq 1 10); do
  if ! ss -ltnH "( sport = :$CANARY_PORT )" | grep -q .; then
    break
  fi
  sleep 1
done
if ss -ltnH "( sport = :$CANARY_PORT )" | grep -q .; then
  echo "canary_cleanup=failed" >&2
  exit 1
fi

shred -u "$env_file"
env_file=""
trap - EXIT
echo "canary=passed image=$CANDIDATE_IMAGE port_closed=true production_untouched=true"
