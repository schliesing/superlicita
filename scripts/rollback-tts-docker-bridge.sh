#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
for unit in tts-docker-bridge.socket tts-docker-bridge.service; do
  deployed="/etc/systemd/system/$unit"
  expected="$ROOT_DIR/deploy/systemd/$unit"
  if [ -e "$deployed" ] && ! cmp -s "$expected" "$deployed"; then
    echo "STOP: drift em $deployed; arquivo preservado" >&2
    exit 1
  fi
done

systemctl stop tts-docker-bridge.socket tts-docker-bridge.service 2>/dev/null || true
systemctl disable tts-docker-bridge.socket 2>/dev/null || true
find /etc/systemd/system -maxdepth 1 -type f \
  \( -name 'tts-docker-bridge.socket' -o -name 'tts-docker-bridge.service' \) -delete
systemctl daemon-reload
test ! -e /etc/systemd/system/tts-docker-bridge.socket
test ! -e /etc/systemd/system/tts-docker-bridge.service
curl --fail --silent --show-error --max-time 10 http://127.0.0.1:8791/health >/dev/null
echo "rollback=ok local_health=200"
