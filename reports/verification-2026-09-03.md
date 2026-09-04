# Recibo de verificacao do Super-Iago

Data: 2026-09-03

## Codigo

- Superlicita: `rtk pytest -q`, 52 testes passaram.
- Superlicita: `rtk ruff check app tests`, zero erros.
- Escriba: 97 testes passaram na bridge interna e no motor de PDF.
- wa-gateway: 4 testes Node e 6 smokes passaram.
- Branches publicadas: Superlicita `feat/super-iago-foundation`, Escriba `feat/super-iago-internal-bridge`.
- Commits principais: Superlicita `fab531a`; Escriba `d206897`; wa-gateway `4b7500c`.

## Frontend

- Next.js 16.3.4.
- Build de producao, TypeScript e seis rotas passaram.
- Interface desktop e mobile enviadas ao Orion com aprovacao solicitada.

## Docker e canarios

- Stack canario com API, web, PostgreSQL/pgvector, Redis, MinIO, worker e scheduler ativa somente em loopback.
- Health da API e web: HTTP 200.
- Busca real: pregao eletronico de servico de limpeza nos proximos 8 dias uteis retornou apenas modalidade 6, com data, orgao, UASG, valor e link.
- Busca historica real: UASG 731060, material SINAPI, ano 2025, encontrou o processo PNCP esperado e ofereceu baixar atas.
- Wizard ETP recusou finalizacao sem informacao obrigatoria e continuou a entrevista.
- UASG 731060 resolvida no Compras.gov.br com nome, UF, CNPJ e situacao.

## Audio local

- `tts-local` preservado em `127.0.0.1:8791`.
- Proxy systemd privado em `172.17.0.1:8791`, sem wildcard nem IPv6, ativo e habilitado.
- Acesso pelos enderecos publicos IPv4 e IPv6 recusado.
- Canario dentro do container: health 200, 10.738 bytes sintetizados e transcricao nao vazia pelo Whisper local.
- Recibo detalhado: `reports/tts-docker-bridge-canary-pass-2026-09-04.md`.

## PaddleOCR

- Repositorio oficial v3.7.0 fixado no commit `b03f46425e8ff4442b268ce449e3eef758146cd4`.
- Clone isolado em `/root/labs/PaddleOCR-v3.7.0`, 246 MB, limpo.
- Revisao de quarentena: 2026-09-13.
- Decisao: PP-OCRv6 Small em worker local separado; PP-StructureV3 somente para layout complexo; PaddleOCR-VL fora deste VPS.
- Documento: `docs/PADDLEOCR.md`.

## Estado comprovado

- Codigo, testes, builds e canarios locais: aprovados.
- Repositorio GitHub privado e PR 1: atualizados.
- Publicacao em dominio permanente e troca do WhatsApp atual: ainda nao executadas. O Dr. Iago existente permanece intacto.
- Autenticacao de usuario e multitenancy: deliberadamente adiados; os tokens entre servicos continuam obrigatorios.
