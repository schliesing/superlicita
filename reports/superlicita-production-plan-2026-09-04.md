# Plano de produção: Superlicita e Super-Iago

Data: 2026-09-04
Coordenador e rollback owner: Codex
Autoridade: Rafa determinou nesta conversa que todas as integrações faltantes sejam concluídas e o Super-Iago funcione.

## Alvo e limite

- Repositório: `/root/Superlicita`, branch `feat/super-iago-foundation`, commit `5568a53`.
- Compose: `/root/Superlicita/docker-compose.yml`, projeto `superlicita`.
- Serviços: API, worker, scheduler, web, PostgreSQL, Redis e MinIO.
- Binds: API `127.0.0.1:18110`, web `127.0.0.1:13115`, MinIO console `127.0.0.1:19001`.
- Redes externas: `driago_default`, `escriba-v2_default`, `twenty_default`.
- Incluído: busca PNCP resiliente, conexões internas, sondas de runtime, CRM, documentos, Dr. IAGO e WhatsApp outbound.
- Excluído nesta etapa: DNS, Nginx, firewall e troca do roteamento inbound do número WhatsApp.

## Estado e backup

- Não existe projeto de produção `superlicita`: nenhum container `superlicita-*` e nenhum volume `superlicita_*` foi encontrado antes do corte.
- Banco anterior: N/A, pois não existe datastore de produção a preservar. O canário usa projeto e volumes separados.
- Rede anterior: N/A para bind público, pois nenhum listener de produção existe. O corte cria somente listeners loopback.
- Dados do canário não serão copiados para produção.

## Canário e identidade

- Reconstruir o projeto `superlicita-canary` a partir do commit exato.
- Provar 65 testes, Ruff, build Next.js e `docker compose config --quiet`.
- Provar health de API e web, busca PNCP com resultado real, perfil com sete integrações `ready`, consulta Twenty, catálogo Escriba e conversão DOCX para PDF com texto verificável.
- Registrar IDs imutáveis das imagens após o canário.
- Juiz independente deve aprovar código, compose, testes, plano e canário antes do corte.

## Cutover, stop point e rollback

- Confirmar commit, árvore rastreada limpa, ausência de projeto de produção, redes externas, locks e portas livres.
- Promover somente as imagens exatas aprovadas no canário e subir com `--no-build`.
- Validar todos os containers, health, binds, rede, busca, perfil, Twenty, Escriba e conversão.
- STOP se commit, imagem, rede, porta, teste, canário, juiz ou integração divergir.
- Rollback automático: `docker compose down --remove-orphans`, sem `--volumes`, preservando os novos volumes para inspeção. Confirmar remoção dos listeners `18110`, `13115` e `19001`.

## Pós-corte

- Registrar Bordo no mesmo minuto.
- Reindexar somente Superlicita.
- DNS/Nginx e roteamento WhatsApp serão gates separados depois da prova local de produção.
