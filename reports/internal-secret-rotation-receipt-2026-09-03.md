# Recibo: rotacao de `SUPERLICITA_APP_SECRET`

Data: 2026-09-03
Resultado: PASS

## Mudanca

- Somente `SUPERLICITA_APP_SECRET` foi regenerado no cofre cifrado.
- API, worker, scheduler e web do projeto `superlicita-canary` foram recriados.
- PostgreSQL, Redis e MinIO foram preservados.
- Nenhum valor de segredo foi impresso, gravado em relatorio ou passado por argv.

## Provas

- Revisor independente: PASS antes da segunda tentativa.
- Backups: SHA-256 do cofre e do dump conferidos antes da mutacao.
- Dump: `pg_restore --list` passou.
- Cofre: 306 entradas e SHA-256 dos nomes inalterado.
- Cofre recifrado: SHA-256 atual `b372bc880337a1351dc8a7bceb7e6c99170c57e01493eb6d3911e0fb210857f3`, diferente do backup anterior como esperado.
- API: healthcheck Docker `healthy`.
- Web: healthcheck Docker `healthy` e HTTP 200.
- Infra: DB, Redis e MinIO `healthy`; worker e scheduler `running`.
- Auth: token interno novo retornou 200; token invalido retornou 401.
- Audio: sintese local produziu 10.903 bytes; Whisper local retornou texto nao vazio.
- Rede: portas 18111, 13117 e 19002 somente em `127.0.0.1`.
- Banco: schema, contagens de linhas e oito tabelas permaneceram identicos.

## Rollback exercitado

- A primeira tentativa detectou uma metrica incorreta antes da recriacao dos consumidores.
- O rollback reinstalou o backup e a igualdade do cofre, auth, audio e banco foi provada.
- A segunda tentativa corrigida passou por completo.
