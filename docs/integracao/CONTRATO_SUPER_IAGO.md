# Contrato operacional do Super-Iago

Versão: 1.0

## Regra central

Super-Iago é o único gate de execução conversacional. WhatsApp, painel e API interna
são canais. Nenhum deles pode chamar diretamente Escriba, CRM, RAG ou navegador.

## Decisão de rota

`POST /api/v1/super-iago/route`

Entrada:

```json
{
  "actor_mode": "empresa",
  "channel": "whatsapp",
  "capability_id": "pesquisar_licitacoes",
  "operation": "buscar"
}
```

Saída:

```json
{
  "capability_id": "pesquisar_licitacoes",
  "operation": "buscar",
  "provider": "superlicita",
  "actor_mode": "empresa",
  "channel": "whatsapp",
  "state": "ready",
  "can_execute": true,
  "approval_ref": null
}
```

Estados:

- `ready`: adapter disponível e ação permitida.
- `approval_required`: falta aprovação humana vinculada.
- `adapter_required`: contrato definido, integração ainda não concluída.
- `quarantine`: componente bloqueado por quarentena técnica.

O endpoint não executa a tarefa. Ele impede que um canal trate capacidade incompleta
como disponível. A execução usa o endpoint tipado do provider somente quando
`can_execute=true`.

## Fronteiras

- `wa-gateway`: autentica webhook, mídia e transporte oficial da Meta.
- `Super-Iago`: modo, intenção, autorização, plano, aprovação e recibo.
- `Superlicita`: licitações, processos, evidências e ferramentas tipadas.
- `Escriba`: documentos, DOCX, PDF, OCR e conversões.
- `Twenty`: organizações, contatos, oportunidades e resumo de relacionamento.
- `RAG`: evidências e histórico de trabalhos isolados por tenant, modo e processo.

## Contexto obrigatório de um trabalho

- identidade e tenant;
- organização;
- modo `empresa` ou `orgao_publico`;
- canal e conversa de origem;
- capacidade e operação;
- chave de idempotência;
- fatos e arquivos de entrada com hash;
- política de aprovação;
- orçamento de tokens e dinheiro;
- recibo de saída.

## Regras para WhatsApp

1. preservar o contrato atual do `wa-gateway` no primeiro corte;
2. correlacionar mensagem, conversa e `job_id`;
3. responder recebimento antes de trabalho longo;
4. executar uma vez por chave de idempotência;
5. entregar arquivo ou link autenticado pelo mesmo canal;
6. nunca declarar envio, protocolo ou publicação sem recibo do destino.

## Modos

### Empresa

O contexto pertence à licitante. Busca, proposta, habilitação, risco e CRM comercial
seguem interesse e autorização da empresa.

### Órgão público

O contexto pertence à Administração. Planejamento, seleção e gestão respeitam
competência, segregação de funções, motivação e revisão humana.

Dados de um modo não entram no outro sem vínculo explícito e autorização.

## Aprovação humana

Assinatura, lance, envio de proposta, protocolo, adjudicação, homologação, publicação
e atos equivalentes exigem aprovação específica. Uma aprovação deve identificar
ator, ação, alvo, conteúdo ou hash, data e expiração.
