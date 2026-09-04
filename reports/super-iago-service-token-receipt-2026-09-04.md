# Recibo: token dedicado Super-Iago e Escriba

Data UTC: 2026-09-04T01:40:35Z
Coordenador e rollback owner: Codex
Autoridade: construcao integral do Super-Iago solicitada pelo Rafa

## Resultado

- `SUPER_IAGO_SERVICE_TOKEN` criado uma vez no cofre central.
- As 306 entradas anteriores foram preservadas por contagem e SHA-256 dos nomes.
- O mesmo valor foi projetado como `SUPER_IAGO_SERVICE_TOKEN` no `.env` do Escriba, sem aparecer em argv, log, relatorio ou Git.
- Cofre final: 307 entradas.
- Hash cifrado final do cofre: `24d1ed84e49f0d78a66b8327c3b7c3058bfa074d33041d174fad49cf32b414cc`.
- Hash final do `.env` do Escriba: `62d126e89b792ac0ba5a8312071da5a18e34c0a5950ebdce3613ed47977e4535`.
- `.env` permaneceu arquivo regular, `root:root`, modo `0600`.

## Gate e rollback

- Backups e hashes do plano foram revalidados imediatamente antes da mutacao.
- Preflight comparou cofre e `.env` atuais com o estado previsto. Drift abortaria antes da mutacao.
- Lock compartilhado do cofre foi adquirido antes do lock da operacao.
- Regressao de concorrencia confirmou recusa com `vault_mutation_lock=busy`.
- Revisor independente retornou PASS antes da mutacao.
- Rollback executavel permanece em `scripts/provision-super-iago-service-token.sh`, restaurando os dois arquivos e validando hashes.

## Provas

- Superlicita: 59 testes passaram; Ruff, Bash e `git diff --check` passaram.
- Escriba: 124 testes locais passaram.
- CI remoto do Escriba: run `33826391121`, sucesso.
- PR do Escriba: `#24`, merge commit `0ea3312cf4759772a21c1ff36d5967ff46b103d5`.
- Container `escriba-v2-escriba-api-1` permaneceu no start `2026-09-03T06:01:56.894032503Z`, saudável.
- Containers do canário Superlicita permaneceram em execução e saudáveis.
- Consumidores reiniciados: nenhum.
- Banco: N/A, sem acesso ou mutacao pelo script.
- Rede: N/A, sem bind, firewall, rota ou listener alterado.
