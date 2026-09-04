# Plano de produção: Super-Iago no número do Dr. Iago

Data: 2026-09-04
Coordenador e rollback owner: Codex
Autoridade: Rafa determinou nesta conversa concluir o Super-Iago e autorizou que ele próprio envie a apresentação proativa no WhatsApp atual.

## Alvo e limite

- Superlicita: `/root/Superlicita`, branch `feat/super-iago-foundation`, código de aplicação `301c9c8` e correção de arranque `2ba6621`.
- Gateway candidato: `/root/worktrees/wa-gateway-super-iago-20260903`, commit `7d7c0fb`; promovido em `/root/wa-gateway` como `2f1b194`.
- Produção existente: Compose `/root/Superlicita/docker-compose.yml`, projeto `superlicita`, atualmente saudável.
- Binds mantidos: API `127.0.0.1:18110`, web `127.0.0.1:13115`, MinIO console `127.0.0.1:19001`.
- Novo canal Claude: systemd `super-iago-claude-channel.service`, listener somente loopback `127.0.0.1:13217`.
- Mesmo número e mesma API oficial Meta já usados pelo Dr. Iago. Nenhum Baileys, QR code, troca de WABA ou número.
- Somente o assinante ativo e permanente chamado Rafael Schliesing é encaminhado ao Claude. Todos os demais remetentes continuam no Dr. Iago atual por fallback.
- Claude autenticado por OAuth da assinatura, modelo Sonnet, esforço `xhigh`, sem chave Anthropic e sem ferramentas internas de shell ou leitura de arquivos.
- Ferramentas expostas somente por MCP: resposta WhatsApp, Superlicita, perfil dinâmico e enriquecimento público.
- Excluído: Apify, VirusTotal, DNS, Nginx, firewall, pagamentos, exclusão de dados, alteração de webhook Meta, WABA ou Graph API.

## Backup e restauração

- Backup: `/root/backups/superlicita-pre-super-iago-20260904T0630Z`.
- Conteúdo: dump PostgreSQL, configuração do gateway, bundles Git dos dois repositórios e `SHA256SUMS`.
- Hashes verificados.
- Restauração ensaiada em PostgreSQL 16 com pgvector: oito tabelas públicas restauradas e consulta à tabela `chunks` aprovada.
- O container temporário de restauração foi removido. Nenhum volume de produção foi apagado.

## Canário e identidade imutável

- Superlicita: Ruff aprovado e 77 testes aprovados.
- Canal Meta/Claude: 2 testes aprovados.
- Gateway: 7 testes aprovados.
- Canário real do canal: OAuth ativo, Sonnet, esforço alto validado antes da fixação em `xhigh`, inbound HTTP 202 e resposta automática via ferramenta `reply`.
- Isolamento: `--tools ""`; Claude não acessou arquivos ou shell.
- Runtime canário: oito integrações e onze capacidades `ready`; PNCP HTTP 200 com 25 resultados; Escriba HTTP 200; Twenty HTTP 200; dossiê CNPJ completo; busca pública de pessoa HTTP 200.
- Imagens candidatas:
  - API: `sha256:d419c24d4a6db6eb5b6d21b418c0fe5194014c17257f6ee6d41ef9b19e876753`
  - worker: `sha256:9ed94bd6a014b5d456b400a8c3aedb823b5a931d158da93764a3bfc881b0a53d`
  - scheduler: `sha256:ee25c1f5ab35b8dfaeacffdcd7a7561676acf34ff3c5d05950d75ffbcb3deac4`
- Juiz independente deve emitir `PASS` explícito antes de qualquer mutação de produção.

## Cutover e stop points

1. Confirmar juiz independente `PASS`, commits, backup e imagens.
2. Cherry-pick de `7d7c0fb` no gateway de produção e repetir os testes.
3. Retag somente das três imagens candidatas e `docker compose up -d --no-build api worker scheduler`.
4. Instalar e iniciar o serviço systemd do canal Claude. Provar active, bind loopback e health HTTP 200.
5. Reiniciar somente o processo PM2 `wa-gateway` e provar health.
6. Provar integrações na API de produção.
7. Injetar evento local com o telefone de Rafael obtido internamente do banco, sem imprimi-lo. O Claude deve chamar o gateway oficial e enviar a apresentação.
8. Confirmar status Meta `sent` ou `delivered` sem expor telefone ou segredo.

STOP imediato se houver divergência de commit, hash, destinatário, bind, OAuth, modelo, esforço, teste, integração, health ou retorno Meta.

## Rollback

- Parar e desabilitar `super-iago-claude-channel.service`.
- Reverter somente o commit promovido no gateway e reiniciar `wa-gateway`.
- Restaurar e subir as imagens anteriores:
  - API: `sha256:5f10abdacdff0dfd9950469981935c1ee84608a70b7efbb1471c778f377f5692`
  - worker: `sha256:6bc29bbc97fbe3ced05744b99cf9886e02d8832a58b5c93e42774ea3c15f03be`
  - scheduler: `sha256:fc161f04a9ddf813e5702ed99c1177f1c38fc3bd7872cc11214135193ec86165`
- Web permanece na imagem `sha256:e1942516799a98278a9b256825a0595ef82e81d510ab7d7fdc57afe762108071` e não entra no corte.
- Não remover volumes. Preservar dados para inspeção e restauração.

## Pós-corte

- Registrar recibo de produção e envio proativo.
- Registrar as mudanças no Bordo e a decisão durável no MCP-Rafa.
- Reindexar Superlicita e wa-gateway.
