#!/usr/bin/env bash
set -euo pipefail

set -a
source <(/root/bin/cofre)
set +a

# Força Claude Code a usar o OAuth da assinatura, sem custo de API por acidente.
unset ANTHROPIC_API_KEY ANTHROPIC_AUTH_TOKEN

if [[ -z "${SUPER_IAGO_CLAUDE_ALLOW_FROM:-}" ]]; then
  driago_db="${DRIAGO_SUBSCRIBERS_DB:-/root/driago/data/driago.db}"
  mapfile -t owner_phones < <(
    sqlite3 "$driago_db" \
      "SELECT phone FROM subscribers WHERE lower(name)='rafael schliesing' AND status='active' AND permanent=1;"
  )
  if [[ "${#owner_phones[@]}" -ne 1 || -z "${owner_phones[0]}" ]]; then
    echo "Não foi possível resolver unicamente o WhatsApp ativo do Rafa." >&2
    exit 78
  fi
  export SUPER_IAGO_CLAUDE_ALLOW_FROM="${owner_phones[0]}"
  unset owner_phones
fi

: "${WA_HUB_AGENT_SECRET:?WA_HUB_AGENT_SECRET ausente no cofre}"
: "${SUPERLICITA_APP_SECRET:?SUPERLICITA_APP_SECRET ausente no cofre}"
: "${SUPER_IAGO_CLAUDE_ALLOW_FROM:?Defina a allowlist de remetentes no cofre}"

cd /root/Superlicita
exec claude \
  --model sonnet \
  --restricted \
  --tools "" \
  --disable-slash-commands \
  --no-chrome \
  --strict-mcp-config \
  --mcp-config /root/Superlicita/.mcp.json \
  --dangerously-load-development-channels server:meta_whatsapp \
  --allowedTools "mcp__meta_whatsapp__reply,mcp__meta_whatsapp__super_iago,mcp__meta_whatsapp__profile,mcp__meta_whatsapp__public_enrichment" \
  --permission-mode auto \
  --effort xhigh
