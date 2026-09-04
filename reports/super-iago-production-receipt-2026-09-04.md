# Recibo de produção: Super-Iago

Data: 2026-09-04
Resultado: produção ativa no mesmo número oficial Meta do Dr. Iago.

## Artefatos ativos

- Superlicita aplicação: `301c9c8eee6313a875e4386b2338593387789702`.
- Correção de arranque do canal: `2ba6621`.
- wa-gateway produção: `2f1b194`.
- API: `sha256:d419c24d4a6db6eb5b6d21b418c0fe5194014c17257f6ee6d41ef9b19e876753`.
- worker: `sha256:9ed94bd6a014b5d456b400a8c3aedb823b5a931d158da93764a3bfc881b0a53d`.
- scheduler: `sha256:ee25c1f5ab35b8dfaeacffdcd7a7561676acf34ff3c5d05950d75ffbcb3deac4`.

## Runtime

- `super-iago-claude-channel.service`: `active/running` somente após readiness do systemd.
- Canal: health HTTP 200 em `127.0.0.1:13217`; nenhum bind público.
- Claude: OAuth first-party, modelo `sonnet`, esforço `xhigh`, `--tools ""` e allowlist de MCP explícita.
- Destinatário Claude: uma única inscrição de Rafael Schliesing, ativa e permanente. Telefone não registrado no recibo.
- wa-gateway: PM2 online e health HTTP 200 em `172.17.0.1:3020`.
- Transporte: API oficial Meta existente; nenhum Baileys, QR code, novo número ou troca de webhook.
- Qualquer remetente fora da allowlist ou qualquer falha do canal volta ao Dr. Iago anterior.

## Provas de produção

- Oito integrações `ready`: PNCP, Dr. Iago, Escriba, Twenty, WhatsApp, pesquisa, ScrapeCreators e voz.
- Onze capacidades `ready`.
- Fontes catalogadas: 19.
- Ferramentas documentais: 13.
- PNCP: HTTP 200, busca real com resultados e fallback oficial.
- Dossiê CNPJ: HTTP 200, empresa encontrada, zero avisos.
- Pesquisa pública de pessoa: HTTP 200, sete perfis.
- CRM Twenty: HTTP 200, intenção `crm_search`.
- Juiz independente final: `PASS`, zero achados e zero ações requeridas.

## Apresentação proativa

- O próprio Iago recebeu o evento, consultou o perfil dinâmico e chamou a ferramenta `reply`.
- A primeira mensagem livre foi recusada de forma assíncrona pela Meta por `Re-engagement message`, pois a janela de 24 horas estava fechada.
- Foi usado o caminho oficial permitido: template aprovado `saudacao_dr_iago`, enviado ao mesmo número.
- Retorno Graph API: HTTP 200 com identificador de mensagem.
- Webhook Meta: status `sent` e depois `delivered` em 2026-09-04 04:12:09 BRT.
- Um template oficial mais completo, `iago_super_apresentacao_v1`, foi cadastrado para futuras apresentações e aguarda a análise normal da Meta.

## Resguardo

- Backup íntegro: `/root/backups/superlicita-pre-super-iago-20260904T0630Z`.
- Quatro hashes SHA-256 aprovados e restauração PostgreSQL com pgvector ensaiada.
- Imagens e passos anteriores de rollback permanecem no plano de produção.
- Escriba não foi alterado neste corte.
