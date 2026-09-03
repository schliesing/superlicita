# Arquitetura do Super-Iago

## Papel

Super-Iago é o gate de execução. Recebe pedido pelo WhatsApp ou painel, autoriza,
classifica, chama ferramentas, valida evidências, grava recibo e devolve resultado.

## Canais

- WhatsApp: canal principal, via wa-gateway e API oficial da Meta.
- painel web: canal operacional e revisão.
- API interna: contrato entre Super-Iago e serviços.

Nenhum canal implementa regra de negócio própria.

## Modos

### Empresa

Pesquisa oportunidades, monitora editais, analisa riscos, organiza habilitação,
prepara propostas e documentos e mantém histórico comercial.

### Órgão público

Apoia planejamento, pesquisa de preços, instrução, seleção, contratação e gestão.
Decisão, assinatura, adjudicação, homologação e publicação permanecem humanas.

## Fluxo

```text
WhatsApp ou painel
        |
        v
Super-Iago
        |
        +-- autorização e modo
        +-- plano de ferramentas
        +-- idempotência
        +-- aprovação humana
        |
        v
Superlicita Core
   |       |       |       |
 PNCP   Governo  Escriba  CRM/RAG
                   |
                 arquivos
```

## Navegação

1. API oficial.
2. Agent Browser.
3. Agent Reach para leitura ou pesquisa sem interação.
4. Playwright com Chrome.
5. Playwright com CloakBrowser.

Todo navegador recebe allowlist de domínio, sessão isolada, política de ação e
fechamento obrigatório.

## Migração

1. manter Dr. IAgo e wa-gateway ativos;
2. expor ferramentas do Superlicita;
3. adicionar adapters no Dr. IAgo;
4. executar em modo sombra;
5. renomear interface para Super-Iago;
6. migrar uma capacidade por vez;
7. preservar rollback até equivalência.
