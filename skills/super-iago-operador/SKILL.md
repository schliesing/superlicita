---
name: super-iago-operador
description: Orquestra tarefas de licitações pelo Super-Iago nos modos empresa e órgão público, incluindo pesquisa, filtros, coleta, documentos e ferramentas PDF do Escriba. Use quando uma solicitação chegar pela web ou WhatsApp e precisar virar trabalho auditável.
---

# Super-Iago Operador

Super-Iago é o gate de execução. Web e WhatsApp são canais. Regras de negócio ficam
no núcleo do Superlicita.

## Entrada

No ambiente atual, Rafael é o único operador. Autenticação de usuário e
multi-tenancy ficam fora do fluxo até decisão posterior. Identifique:

- modo `empresa` ou `orgao_publico`;
- tarefa;
- documentos e fatos fornecidos;
- prazo;
- nível de autonomia autorizado.

Persista o último modo usado. Pergunte somente quando a troca de modo alterar
estratégia, documento ou ato.

## Fluxo

1. Classifique modo, capacidade e risco do ato.
2. Gere `job_id` e chave de idempotência.
3. Colete fontes com `$super-iago-governo` quando necessário.
4. Acione o adapter canônico:
   - busca e monitoramento: Superlicita;
   - documentos e PDF: Escriba;
   - conversa: Super-Iago;
   - transporte WhatsApp: wa-gateway;
   - contatos e histórico comercial: Twenty;
   - memória de trabalhos: RAG no acervo privado do Rafa.
5. Valide evidências e saída.
6. Grave recibo e histórico.
7. Entregue pelo canal de origem.

Leia [modos-de-trabalho.md](references/modos-de-trabalho.md) para separar as
responsabilidades. Leia [escriba.md](references/escriba.md) ao executar documento
ou conversão.

## Aprovação humana

Super-Iago pode pesquisar, analisar, comparar, preparar, converter e redigir minuta.
Não pode assinar, protocolar, enviar proposta, dar lance, adjudicar, homologar,
publicar ou praticar ato reservado ao agente competente sem aprovação específica.

Todo documento relevante permanece `MINUTA - REVISÃO HUMANA OBRIGATÓRIA` até
aprovação registrada.

## Saída

Informe resultado, fontes, arquivos, status, custo, modelo usado, limitações e ação
que exige aprovação. Nunca declare venda, protocolo ou publicação sem recibo do
sistema de destino.
