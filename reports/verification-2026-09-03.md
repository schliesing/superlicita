# Recibo de verificação da fundação Super-Iago

Data: 2026-09-03

## Código

- `rtk pytest -q`: 18 testes passaram.
- `python3 -m ruff check .`: sem erro.
- `rtk git diff --check`: sem erro de whitespace.
- busca por defaults inseguros, `TODO` e `FIXME` no escopo alterado: sem ocorrência.
- busca por U+2014 no escopo alterado: sem ocorrência.

## Frontend

- Next.js: `16.3.4`.
- React e React DOM: `19.2.4`.
- `npm audit --omit=dev`: zero vulnerabilidades conhecidas.
- `rtk npm run build`: compilação, TypeScript e cinco rotas concluídos.
- lockfile criado e Dockerfile alterado para `npm ci`.

## Docker

- `docker compose config --no-env-resolution -q`: configuração válida.
- portas reservadas e livres na verificação: `127.0.0.1:18110`, `:13115` e `:19001`.
- nenhum container do Superlicita foi iniciado.
- segredos e `DATABASE_URL` passaram a ser obrigatórios.

## Skills e navegadores

- `super-iago-governo`: validação da skill passou.
- `super-iago-operador`: validação da skill passou.
- links instalados em `/root/.codex/skills` e `/root/.agents/skills`.
- Agent Browser: `0.36.0`, commit
  `eb05921bad874cd2a1b4fa5d1149f1ed26576cae`.
- SHA-256 do binário:
  `56d15181e51e00213f907fcf39707cfc76bfa804ff20f5a9373661c73f96de5e`.
- canário Agent Browser: PNCP abriu, snapshot interativo foi produzido e a sessão
  foi fechada.
- Playwright: wrapper respondeu.
- CloakBrowser: wrapper `0.5.10`, Chromium `146.0.7680.177.5`, lançamento passou.

## Limite da entrega

Esta fundação não altera produção. Escriba, Twenty, RAG, wa-gateway e Agent Browser
continuam bloqueados no perfil do Super-Iago até seus adapters e gates específicos
passarem. O endpoint de rota reporta esse estado e não simula disponibilidade.
