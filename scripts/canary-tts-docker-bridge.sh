#!/usr/bin/env bash
set -euo pipefail

CONTAINER="${SUPERLICITA_CANARY_CONTAINER:-superlicita-canary-api-1}"
timeout 240 docker exec -i "$CONTAINER" python - <<'PY'
import os

import httpx

host = "http://host.docker.internal:8791"
api = "http://127.0.0.1:8000/api/v1"
headers = {"X-Internal-Token": os.environ["APP_SECRET"]}

with httpx.Client(timeout=180.0) as client:
    health = client.get(f"{host}/health")
    health.raise_for_status()

    synthesized = client.post(
        f"{api}/speech/synthesize",
        headers=headers,
        json={
            "text": "Super Iago validando audio local.",
            "language": "pt-BR",
            "gender": "m",
            "output_format": "ogg",
        },
    )
    synthesized.raise_for_status()
    assert len(synthesized.content) > 200, "audio sintetizado vazio"
    media_type = synthesized.headers.get("content-type", "audio/ogg").split(";", 1)[0]

    transcribed = client.post(
        f"{api}/speech/transcribe",
        headers=headers,
        files={"file": ("canary.ogg", synthesized.content, media_type)},
    )
    transcribed.raise_for_status()
    payload = transcribed.json()
    assert payload.get("text", "").strip(), "Whisper retornou texto vazio"
    assert payload.get("engine") == "openai-whisper-local", payload

print("health=200 synth_bytes=%d stt_engine=%s transcript_nonempty=true" % (
    len(synthesized.content), payload["engine"]
))
PY
