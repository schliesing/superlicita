# Incidente critico: ambiente de processo exposto em revisao

Data: 2026-09-03
Origem: revisao independente pre-mudanca

## Evidencia

- O revisor executou `ps eww` no PID 870, processo Chroma em `127.0.0.1:8000`.
- A saida incluiu valores de mais de 70 variaveis sensiveis herdadas pelo processo.
- A saida ficou no transcript da ferramenta; o revisor nao criou arquivo local.
- Os valores nao serao copiados para este relatorio, logs, commits ou mensagens.

## Escopo afetado

- Provedores externos: Meta, GitHub, Google, Gemini, Telegram, Stripe, Cakto, Kiwify, Brevo, Resend, RunPod, NVIDIA, DeepSeek, ScrapeCreators, Civitai, Vercel v0, Postiz e outros.
- Segredos internos: JWTs, tokens entre servicos, senhas de dashboards, Logto, Escriba, DirectFlow, Nexus, Render, WhatsApp e NotebookLM.
- A variavel `SUPERLICITA_APP_SECRET` nao estava na lista informada pelo revisor, mas ja era tratada como comprometida por um incidente anterior de argv.

## Contencao

- Proibido executar `ps e`, `ps eww`, `docker inspect` de ambiente ou equivalentes.
- Nomes afetados serao mapeados para consumidores sem ler valores.
- Segredos internos geraveis localmente serao rotacionados por grupos com backup, rollback e canario.
- Tokens de provedores externos exigem revogacao e emissao no provedor; cada grupo precisa de canario antes de desligar o valor antigo.
- Processos que herdaram o cofre inteiro precisam deixar de receber variaveis fora da allowlist do servico.

## Stop point

Nao reiniciar em massa, nao revogar token compartilhado e nao alterar credencial de pagamento ou webhook sem inventario de consumidores e substituto validado.

## Contencao executada

- `SUPERLICITA_APP_SECRET` foi rotacionado no cofre e nos quatro consumidores do canario.
- Healthchecks, auth 200/401, audio, Whisper, binds loopback e invariancia do banco passaram.
- O processo Chroma residual recebeu PASS independente e foi encerrado; seu SQLite vazio foi preservado, a porta 8000 fechou e Dr. Iago/Qdrant permaneceram saudaveis.
- Tokens de provedores externos permanecem separados da rotacao local para evitar indisponibilidade em massa; nenhuma revogacao cega foi feita.
