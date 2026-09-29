# Recibo pré-corte: Super-Iago

Data: 2026-09-04
Escopo: ativar o Iago com Claude no mesmo número oficial Meta do Dr. Iago.

## Identidade candidata

- Superlicita: `301c9c8eee6313a875e4386b2338593387789702`.
- wa-gateway: `7d7c0fba69034eb14620202f2c81e20ddc866e9f`.
- OAuth Claude: `loggedIn=true`, `authMethod=oauth_token`, `apiProvider=firstParty`.
- Runtime planejado: `--model sonnet --effort xhigh --tools ""`.
- Canal planejado: `127.0.0.1:13217`, sem exposição pública.
- Destinatário: exatamente um assinante chamado Rafael Schliesing, ativo, permanente e de origem manual. O telefone não foi impresso.

## Verificações frescas

- Superlicita: Ruff aprovado; pytest `77 passed`.
- Canal Claude/Meta: `2 passed`, zero falhas.
- wa-gateway: `7 passed`, zero falhas; smoke `6 passed`, zero falhas.
- Testes de gateway provam: canal aceito sem resposta duplicada, HTTP 403 retorna ao Dr. Iago e canal offline retorna ao Dr. Iago.
- Produção atual permanece saudável antes do corte: web, API, worker, scheduler, Redis, PostgreSQL e MinIO ativos; web, API, Redis, PostgreSQL e MinIO com health aprovado.
- Canário funcional já medido: oito integrações e onze capacidades prontas; PNCP 200 com 25 resultados; Escriba 200; Twenty 200; dossiê CNPJ completo; busca pública de pessoa 200.

## Backup e rollback

- Backup: `/root/backups/superlicita-pre-super-iago-20260904T0630Z`.
- Quatro hashes SHA-256 verificados novamente: dump PostgreSQL, configuração do gateway e dois bundles Git.
- Restauração do dump já ensaiada em container temporário `pgvector/pgvector:pg16`: oito tabelas públicas e tabela `chunks` legíveis. Container temporário removido.
- Imagens anteriores e passos exatos de rollback estão registrados no plano de produção.
- Nenhum volume será removido no rollback.

## Segurança e escopo

- Transporte WhatsApp: API oficial Meta existente.
- Nenhum Baileys, QR code, novo número, nova WABA, alteração de webhook Meta, DNS, Nginx ou firewall.
- O canal falha fechado quando a allowlist está vazia e usa segredo compartilhado para enviar pelo gateway.
- Claude recebe somente ferramentas MCP explícitas; não recebe shell nem leitura do VPS.
- Apify e VirusTotal estão excluídos do catálogo e do corte.
- Relatórios de juiz anteriores a `301c9c8` são históricos e não têm autoridade sobre este corte. Este recibo e um novo julgamento independente são a evidência vigente.

## Critério de promoção

Somente um novo JSON de juiz independente com `verdict=PASS` autoriza a promoção. Qualquer divergência gera STOP antes da primeira mutação de produção.
