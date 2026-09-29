# Plano de rotacao: SUPERLICITA_APP_SECRET

Data: 2026-09-03
Autoridade: correcao obrigatoria apos uso do token em argumento de processo durante verificacao
Coordenador e rollback owner: Codex

## Alvo e limite

- Host: `vmi3203802.contaboserver.net`.
- Segredo: somente a entrada `SUPERLICITA_APP_SECRET` do cofre central cifrado.
- Consumidores encontrados: API e web do projeto Docker `superlicita-canary`.
- Servicos a recriar: `api`, `worker`, `scheduler` e `web` do canario.
- Preservados: PostgreSQL, Redis, MinIO, Dr. Iago, Escriba, wa-gateway, firewall, DNS e demais entradas do cofre.
- Rede: aplicavel somente ao rebind dos mesmos listeners loopback `127.0.0.1:18111` e `127.0.0.1:13117`; nenhuma exposicao nova.
- Banco: aplicavel de forma idempotente no startup da API. Dump pre-mudanca obrigatorio; nenhuma migracao ou exclusao autorizada.

## Backup

- Cofre cifrado: copia `0600` com SHA-256, retencao minima de 30 dias.
- Banco canario: `pg_dump -Fc`, validado por `pg_restore --list`, retencao minima de 30 dias.
- Fingerprint pre-mudanca: schema, contagem exata das linhas e total de tabelas em `DB_FINGERPRINT.before`.
- Estado Compose e hashes ficam no recibo.
- Nenhum valor de segredo entra em arquivo de relatorio, argv ou log.

## Mutacao

1. Editar o arquivo temporario do `cofre --edit` somente em `/dev/shm` usando `scripts/rotate-superlicita-app-secret.py`. O editor recusa symlink, hardlink, permissao ampla, dono inesperado e descritor fora de `/dev/shm/cofre.*`.
2. Executar `cofre-lint` e confirmar que a contagem de nomes nao caiu.
3. Recriar somente `api`, `worker`, `scheduler` e `web` por `scripts/recreate-canary-app.sh`.
4. O script fixa projeto `superlicita-canary`, bind `127.0.0.1`, portas `18111`, `13117`, `19002` e escrita no Twenty desativada.

## Canario

- `scripts/canary-internal-auth.sh`: token novo dentro do ambiente do container retorna 200; token invalido retorna 401; nenhum valor e impresso.
- `scripts/canary-tts-docker-bridge.sh`: sintese e transcricao locais continuam funcionais.
- `scripts/canary-compose-state.sh`: DB, Redis, MinIO, API e web ficam `healthy`; worker e scheduler ficam `running`; web responde 200.
- `scripts/canary-compose-state.sh`: `ss` comprova binds somente em `127.0.0.1:18111`, `127.0.0.1:13117` e `127.0.0.1:19002`.
- `scripts/db-fingerprint.sh`: resultado depois da rotacao deve ser identico ao arquivo pre-mudanca.

## Stop point e rollback

Qualquer falha do lint, queda na contagem de nomes, container unhealthy, bind inesperado, auth diferente de 200/401, audio falho ou banco inconsistente exige:

1. Executar `scripts/rollback-superlicita-app-secret.sh` para validar os hashes, restaurar a copia cifrada do cofre, conferir 306 entradas de variaveis e o SHA-256 dos nomes, recriar os quatro consumidores e repetir todos os canarios.
2. Se o fingerprint do banco divergir, o script para sem tocar nos dados e informa o comando exato com `--restore-database`.
3. Usar `scripts/rollback-superlicita-app-secret.sh --restore-database` somente depois da divergencia comprovada; o dump e restaurado e o fingerprint e verificado novamente.

O rollback nunca imprime o valor restaurado.

## Comandos exatos

Rotacao:

```bash
cd /root/Superlicita
./scripts/rotate-and-canary-superlicita.sh
```

O orquestrador valida os hashes do cofre e do dump, executa `pg_restore --list`, confere o fingerprint pre-mudanca e segura `/run/lock/superlicita-secret-rotation.lock` durante toda a mudanca. O mesmo lock permanece herdado pelo rollback. Falha de rollback retorna status 70 e nunca e ocultada.

O cofre pre-mudanca tem 381 linhas nao vazias, mas 306 entradas de variaveis. O gate usa 306 e o SHA-256 dos nomes ordenados; comentarios e linhas auxiliares nao contam como segredos.

Rollback sem banco:

```bash
cd /root/Superlicita
./scripts/rollback-superlicita-app-secret.sh
```

Rollback com banco, somente se o fingerprint divergir:

```bash
cd /root/Superlicita
./scripts/rollback-superlicita-app-secret.sh --restore-database
```
