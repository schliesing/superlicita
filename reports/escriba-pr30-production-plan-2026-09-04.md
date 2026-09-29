# Plano de produção: ponte Escriba para Super-Iago

Data: 2026-09-04
Coordenador e rollback owner: Codex
Autoridade: Rafa determinou nesta conversa que todas as integrações faltantes do Superlicita sejam concluídas e o Super-Iago funcione.

## Alvo e limite

- Host: VPS atual do Rafa.
- Serviço: `escriba-v2-escriba-api-1`.
- Compose: `/root/escriba-v2/docker-compose.yml`, somente `escriba-api`.
- Fonte candidata: PR Escriba #30, commit `9fc07c2b5fffddb907778498f804264b27aa1644`.
- Imagem candidata: `escriba-v2:super-iago-9fc07c2`.
- ID imutável da imagem candidata: `sha256:342884147edc41a08ac656972fd7482bc1c004b02e05e48883fe83c983132f74`.
- Bind preservado: `127.0.0.1:8090`.
- Incluído: ponte interna autenticada e motor local somente nessa ponte.
- Excluído: interface pública, default Stirling, banco, schema, DNS, Nginx, firewall e outros containers.

## Estado, backup e rollback

- Imagem atual: `sha256:a446bc42aa3bf8459ed2e32e3812b935c7984d7425dff3de173b10fa4c795675`, saudável e em `127.0.0.1:8090`.
- Backup SQLite: `/root/vps-ops/backups/escriba-super-iago-pr30-20260904T0330/escriba.db.before`.
- SHA-256 do backup SQLite: `f3e9b9213ec2f2f8fffc3cecd4b8c0c44bc4312a059f9e6b7544e5d2713ca88f`.
- O backup passou `PRAGMA integrity_check` após restauração isolada em `/dev/shm`.
- Backup do compose: `/root/vps-ops/backups/escriba-super-iago-pr30-20260904T0330/docker-compose.yml.before`, SHA-256 `7faa76f594ba070c231b86c79027a58c5a4fc850e839549e029a43f7ab0aa046`.
- Diretório modo `0700`; arquivos modo `0600`.
- Rollback: repontar `escriba-v2:latest` à imagem anterior, recriar somente `escriba-api`, validar imagem, health, bind, HTTP e SQLite.
- O banco não será restaurado automaticamente: o corte não altera schema nem dados, e restaurar poderia apagar trabalho legítimo posterior.

## Rede e banco

- Rede aplicável: nenhum bind, firewall, rota ou vhost muda. Canário usa `127.0.0.1:18095`; produção permanece `127.0.0.1:8090`.
- Banco aplicável: SQLite permanece montado sem migração. Integridade é validada antes e depois.

## Canário e stop point

- Construir o commit exato em imagem imutável.
- Executar container isolado, read-only, sem volumes de produção, com limites de CPU, memória, PIDs e capacidades removidas.
- Validar health, rejeição sem token, catálogo autenticado, rotação, Word para PDF, PDF para Word e OCR.
- Remover o container e provar fechamento da porta.
- STOP antes do corte se commit, imagem, backup, restore, lock, bind, integridade, canário ou revisão independente divergir.
- Durante o corte, qualquer falha executa rollback automático.

## Verificação final

- Ponte completa contra `127.0.0.1:8090`.
- Superlicita canário deve mostrar `escriba=ready` e `ferramentas_pdf=ready`.
- API do Escriba saudável, bind loopback e SQLite `ok`.
- Registrar Bordo e reindexar Escriba e Superlicita.

## Evidência antes do corte

- PR #30: CI `quality` verde, mergeável, commit exato confirmado.
- Suite do candidato: 126 testes passaram; Ruff passou.
- Canário isolado: catálogo, health, rejeição sem token, rotação, Word para PDF, PDF para Word e OCR passaram.
- Cleanup: `127.0.0.1:18095` fechado; produção preservada na imagem anterior, saudável e em loopback.
- Revisão independente pré-canário: PASS do juiz local `mloc`.
