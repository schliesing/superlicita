#!/usr/bin/env bash
set -euo pipefail

CONTAINER="${SUPERLICITA_DB_CONTAINER:-superlicita-canary-db-1}"

schema_hash="$({
  timeout 30 docker exec -i "$CONTAINER" \
    pg_dump -U licita -d licita --schema-only --no-owner --no-privileges
} | sed '/^\\restrict /d; /^\\unrestrict /d' | sha256sum | awk '{print $1}')"

counts="$({
  timeout 30 docker exec -i "$CONTAINER" psql -X -U licita -d licita -At <<'SQL'
SELECT format(
  'SELECT %L || E''\\t'' || count(*) FROM %I.%I;',
  schemaname || '.' || tablename,
  schemaname,
  tablename
)
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY tablename
\gexec
SQL
} | LC_ALL=C sort)"

counts_hash="$(printf '%s\n' "$counts" | sha256sum | awk '{print $1}')"
table_count="$(printf '%s\n' "$counts" | sed '/^$/d' | wc -l)"

printf 'schema_sha256=%s rows_sha256=%s tables=%s\n' \
  "$schema_hash" "$counts_hash" "$table_count"
