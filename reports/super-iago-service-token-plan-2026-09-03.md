# Plano: token dedicado Super-Iago e Escriba

Data: 2026-09-03
Coordenador e rollback owner: Codex

## Motivo

`ESCRIBA_SERVICE_TOKEN` autentica o Escriba no servico de contas. A ponte do Super-Iago precisa de segredo proprio para nao misturar fronteiras.

## Expansao

- Criar `SUPER_IAGO_SERVICE_TOKEN` no cofre sem alterar nenhuma entrada existente.
- Projetar a mesma entrada em `/root/escriba-v2/.env`, arquivo local usado pelo container atual.
- Nao reiniciar consumidor nesta etapa.
- O editor e a projecao recusam symlink, hardlink, dono incorreto e modo diferente de `0600`.
- Banco: N/A. O script nao abre conexao, nao executa cliente SQL e escreve somente o cofre cifrado e o `.env` do Escriba.
- Rede: N/A. O script nao cria bind, rota, regra de firewall ou listener e nao reinicia consumidor.

## Backup

- Cofre cifrado: `/root/vps-ops/backups/super-iago-escriba-cutover-20260903T2225/cofre.env.age.before`, SHA-256 `b372bc880337a1351dc8a7bceb7e6c99170c57e01493eb6d3911e0fb210857f3`.
- `.env` do Escriba: backup cifrado `escriba.env.age.before`, SHA-256 `cd2a11890cf59fd1f41896d581029cfc482c6bc58e5663194931475cc691f387`.
- Restore do `.env` cifrado foi provado por hash do plaintext, sem gravar outra copia em disco.
- Nenhum valor aparece em argv, log, relatorio ou Git.

## Stop point e rollback

- Qualquer falha de hash, lint, contagem, nome duplicado, projecao ou permissao para a operacao.
- `scripts/provision-super-iago-service-token.sh` adquire primeiro o lock compartilhado da mutacao do cofre e depois o lock proprio da operacao.
- O preflight compara o cofre e o `.env` atuais com os hashes e os 306 nomes esperados. Drift aborta antes da mutacao.
- O script restaura automaticamente os dois arquivos se falhar depois do inicio da mutacao.
- O preflight sem mutacao e `scripts/provision-super-iago-service-token.sh --check-only`.
- Falha no rollback retorna status 70.
- Como nenhum consumidor reinicia nesta etapa, restaurar os dois arquivos recupera integralmente o estado anterior.

## Aceite

- Cofre passa no lint.
- Passa de 306 para 307 entradas, com todas as 306 anteriores invariaveis.
- Nova entrada aparece uma vez.
- Hash do valor projetado no `.env` coincide com o cofre.
- Containers continuam intocados.
