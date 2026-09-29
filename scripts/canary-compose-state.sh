#!/usr/bin/env bash
set -euo pipefail

for service in db redis minio api web; do
  state="$(docker inspect --format '{{.State.Status}} {{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "superlicita-canary-${service}-1")"
  if [[ "$state" != "running healthy" ]]; then
    printf 'service=%s state=%s expected=running_healthy\n' "$service" "$state" >&2
    exit 1
  fi
done

for service in worker scheduler; do
  state="$(docker inspect --format '{{.State.Status}}' "superlicita-canary-${service}-1")"
  if [[ "$state" != "running" ]]; then
    printf 'service=%s state=%s expected=running\n' "$service" "$state" >&2
    exit 1
  fi
done

curl -fsS --max-time 10 -o /dev/null http://127.0.0.1:13117/

listeners="$(ss -H -ltn '( sport = :18111 or sport = :13117 or sport = :19002 )')"
for port in 18111 13117 19002; do
  if ! grep -Eq "127\\.0\\.0\\.1:${port}[[:space:]]" <<<"$listeners"; then
    printf 'listener=%s expected=127.0.0.1 missing=true\n' "$port" >&2
    exit 1
  fi
done
if grep -Eq '(^|[[:space:]])(0\.0\.0\.0|\*|\[::\]):(18111|13117|19002)[[:space:]]' <<<"$listeners"; then
  printf 'unexpected_wildcard_listener=true\n' >&2
  exit 1
fi

printf 'healthy=db,redis,minio,api,web running=worker,scheduler web=200 loopback=18111,13117,19002\n'
