# Plano de desdobramento do Superlicita

Data da auditoria: 2026-09-03

Status: fundação em implementação autorizada. Produção permanece sem alteração até
os gates de segurança, canário e rollback.

## 1. Decisão recomendada

Construir o Superlicita como produto único, sem reescrever os ativos maduros do VPS.

- Superlicita: marca pública e produto.
- LicitaCore: nome interno do núcleo de domínio, evitando renomeação técnica desnecessária.
- Landing pública: aquisição e venda, sem acesso às APIs internas.
- Painel autenticado: operação de licitações, documentos, CRM, dossiês e atendimento.
- Dr. IAgo: interface conversacional pelo WhatsApp, usando o gateway oficial já existente.

Domínios recomendados:

- `superlicita.licitatech.online`: landing pública.
- `painel-superlicita.licitatech.online`: aplicação autenticada.

## 2. O que veio no ZIP

O pacote contém uma base funcional, não apenas uma proposta textual:

- API FastAPI.
- interface Next.js.
- busca e monitoramento do PNCP.
- ingestão documental e RAG híbrido.
- geração de artefatos em Markdown, DOCX e PDF.
- PostgreSQL com pgvector, Redis/Celery e MinIO previstos no Compose.
- testes iniciais.
- proposta de absorção do Escriba e do Dr. IAgo.

O projeto foi extraído em `/root/Superlicita` e indexado no grafo de código.

## 3. Diagnóstico

### Base aproveitável

- Modelo inicial de fontes, documentos, chunks, monitores e artefatos.
- Busca PNCP determinística, com paginação, curadoria e ranking.
- RAG híbrido real, combinando vetor e busca textual.
- processamento assíncrono com Celery.
- política explícita de evidência, origem e revisão humana.
- API e interface já separadas.

### Bloqueadores antes de qualquer publicação

1. Autenticação insuficiente

   A API usa apenas um token interno. As rotas Next.js injetam esse token no servidor, mas não autenticam o usuário. Se a interface for publicada assim, visitantes poderão acionar funções internas.

2. Multitenancy incompleto

   Existe um tenant padrão fixo. Não há resolução de conta, RBAC, isolamento comprovado nem política por organização.

3. Compose exigia correção para o VPS atual

   As portas originais `8000` e `3000` já são usadas. O Compose agora reserva por
   padrão `18110`, `13115` e `19001`, todos em loopback e livres na verificação de
   03/09/2026. Uma nova verificação continua obrigatória antes de iniciar.

4. Infraestrutura duplicada

   O pacote cria PostgreSQL, Redis e MinIO próprios, embora o VPS já tenha PostgreSQL com pgvector, Qdrant e outras camadas operacionais. A duplicação aumenta disco, RAM, backup e manutenção.

5. Reprodutibilidade ainda parcial

   O frontend passa a usar lockfile e `npm ci`. As imagens de infraestrutura ainda
   precisam ser fixadas por digest antes do canário de produção.

6. Upload documental incompleto

   O upload aceita arquivos grandes em memória. Faltam streaming, cota por conta, antivírus, quarentena, proteção contra arquivos maliciosos e política de retenção.

7. Geração documental abaixo do Escriba

   O gerador do pacote é simples. Não preserva a maturidade do Escriba em templates, fidelidade DOCX, controle de qualidade, revisão e compensação de cota.

8. Validação visual falsa-positiva

   A validação atual do PDF apenas confirma que uma página virou PNG. Ela não detecta corte, sobreposição, página vazia ou quebra de layout.

9. Domínio licitatório incompleto

   O PNCP cobre uma parte do fluxo. Ainda faltam snapshots de estado, confirmação real de disputa, classificação completa das oportunidades, adapters para outras plataformas e rastreabilidade por campo.

10. Cobertura de testes insuficiente

    Existem testes básicos, mas faltam autenticação, isolamento por tenant, upload seguro, RAG, geração documental, workers, integrações, WhatsApp, CRM, dossiês e testes ponta a ponta.

## 4. O que absorver e o que reutilizar

### Escriba

Reutilizar como serviço documental canônico.

- templates e preenchimento fiel.
- renderização e conversão.
- avaliação de qualidade.
- estado `needs_review`.
- quotas, cobrança e compensação.
- progresso e observabilidade.

Primeiro passo: criar um adapter no Superlicita. Reescrita só depois de equivalência comprovada em modo sombra.

### Dr. IAgo

Reutilizar capacidades, não o handler monolítico.

- pesquisa PNCP e alertas.
- RAG e reranking existentes.
- investigação de CNPJ e fontes públicas.
- experiência conversacional.

O Superlicita deve expor ferramentas tipadas. O Dr. IAgo vira cliente dessas ferramentas.

### WhatsApp

Usar o `wa-gateway` existente e a API oficial da Meta. Não duplicar credenciais nem reativar transporte legado.

### Twenty CRM

Manter como CRM interno canônico para contatos, empresas e oportunidades comerciais. O estado operacional da licitação fica no banco do Superlicita e sincroniza somente o necessário com o Twenty.

### Contas e cobrança

Reutilizar Logto e `licitatech-accounts` para identidade, organizações, permissões, planos e direitos de uso.

### Busca semântica

Não escolher Qdrant ou pgvector por preferência. Criar um conjunto de consultas reais, medir relevância, latência, RAM e custo operacional. Adotar um motor principal e um contrato que permita troca.

## 5. Arquitetura alvo

```text
Landing pública
    |
    v
Contas e checkout
    |
    v
Painel autenticado ---- Dr. IAgo / WhatsApp
          |                    |
          +--------+-----------+
                   v
            API Superlicita
                   |
     +-------------+-------------+
     |             |             |
  PNCP/fontes   Documentos     CRM/dossiês
     |          via Escriba     via adapters
     |
  RAG avaliado e versionado
```

Princípios:

- um núcleo de domínio.
- adapters para sistemas existentes.
- trilha de auditoria imutável.
- evidência e fonte por campo importante.
- tarefas assíncronas idempotentes.
- nenhuma chamada privilegiada exposta pela landing.
- custo e tokens registrados por trabalho.
- rollback em cada migração.

## 6. Plano de execução por gates

### Gate 0: identidade e versionamento

- confirmar Superlicita como marca e LicitaCore como nome interno.
- confirmar as duas superfícies: landing e painel.
- criar repositório Git dedicado e privado.
- registrar o hash do ZIP como origem.
- remover metadados do macOS do código de trabalho, preservando o ZIP original.
- criar branches ou worktrees dedicados para cada integração.

Saída: baseline rastreável, sem tocar produção.

### Gate 1: contratos e mapa de absorção

- documentar contratos de oportunidade, disputa, documento, dossiê, evidência, usuário, organização e auditoria.
- mapear cada capacidade para `reusar`, `adaptar`, `migrar` ou `descartar`.
- definir responsabilidade do Superlicita, Escriba, Dr. IAgo, Twenty, gateway e contas.

Saída: ADRs e matriz de integração aprovados.

### Gate 2: segurança e contas

- integrar Logto e `licitatech-accounts`.
- implementar organizações, tenant resolver e RBAC.
- fechar as rotas proxy do Next.js.
- adicionar limites de uso, auditoria e proteção contra abuso.
- mover toda configuração sensível para o cofre.
- endurecer upload, links externos e processamento de arquivos.

Saída: teste de isolamento e autorização passando.

### Gate 3: dados e PNCP

- criar banco ou schema dedicado no PostgreSQL central após validar backup e capacidade.
- consolidar a busca determinística do pacote com a coleta madura do Dr. IAgo.
- implementar snapshots de fonte e vigência.
- completar a máquina de estados da oportunidade.
- distinguir inferência temporal de confirmação real de disputa.
- priorizar novas plataformas por uso comercial comprovado.

Saída: consulta e monitor em modo sombra, comparados com a operação atual.

### Gate 4: serviço documental

- criar adapter para o Escriba.
- versionar pedido, evidências, template, saída e aprovação.
- validar DOCX e PDF de forma estrutural e visual.
- impedir documento final sem evidência suficiente ou revisão exigida.

Saída: lote real comparado, sem substituir o Escriba ainda.

### Gate 5: Dr. IAgo e WhatsApp

- transformar ações do Superlicita em ferramentas tipadas.
- rotear pelo `wa-gateway`.
- adicionar correlação, idempotência, outbox, retry e dead-letter.
- separar conversa, autorização e execução de negócio.

Saída: canário privado com número autorizado.

### Gate 6: CRM, dossiês e RAG

- integrar contatos e empresas com o Twenty.
- manter o ciclo da licitação no Superlicita.
- extrair o dossiê de CNPJ para serviço tipado.
- registrar fonte, data, vigência e confiança por informação.
- executar benchmark de RAG e adotar um motor principal.

Saída: dossiê e recuperação avaliados com casos reais.

### Gate 7: produto e páginas

- executar a descoberta do Impeccable e criar `PRODUCT.md`.
- criar sistema visual e `DESIGN.md` com referência do Refero.
- desenhar landing orientada à oferta e receita.
- desenhar painel operacional separado.
- validar desktop e mobile em navegador real.
- enviar imagens e documentos ao Orion para aprovação antes do uso.

Saída: landing e painel aprovados visualmente, ainda sem publicação pública.

### Gate 8: qualidade e operação

- testes unitários, integração, contrato e ponta a ponta.
- testes de tenant, permissões, prompt injection e upload hostil.
- teste de restauração de backup.
- observabilidade, alertas, orçamento e uso por tarefa.
- imagens fixadas por digest e dependências travadas por lockfile.
- canário com rollback imediato.

Saída: recibo de segurança, restauração e operação.

### Gate 9: publicação permanente

- executar o gate de mudança de produção.
- alocar portas loopback livres após nova verificação ao vivo.
- configurar proxy, TLS, DNS e domínio permanente.
- publicar landing e painel em destinos separados.
- verificar DNS público, HTTP, login, fluxo principal e rollback.

Saída: URLs permanentes e fluxo autenticado comprovado.

### Gate 10: migração gradual

- duplicar chamadas em modo sombra.
- comparar resultado, latência, custo e falhas.
- migrar uma capacidade por vez.
- manter janela de rollback.
- remover duplicação somente após equivalência comprovada.

Saída: Superlicita assume cada capacidade sem interromper os produtos atuais.

## 7. Ordem econômica

1. Reusar infraestrutura e serviços maduros.
2. Usar regras determinísticas para filtro, status e validação.
3. Usar embeddings locais onde a qualidade for suficiente.
4. Chamar LLM somente para síntese, explicação e produção documental.
5. Aplicar cache, deduplicação e limite de orçamento por trabalho.
6. Registrar tokens, custo, modelo, latência e resultado.
7. Não contratar nova infraestrutura ou provedor antes de medir a necessidade.

## 8. Critérios para começar a implementação

- decisão sobre marca, nome interno e superfícies.
- repositório dedicado criado.
- matriz de absorção aprovada.
- arquitetura de autenticação aprovada.
- portas e recursos verificados novamente no momento do deploy.
- backup e rollback definidos antes de qualquer integração em produção.

## 9. Referências técnicas verificadas

- PNCP: https://www.gov.br/pncp/pt-br/pncp/manuais
- manual técnico PNCP: https://pncp.gov.br/manual/pt-br/latest/singlehtml/index.html
- tags e digests no Docker Compose: https://docs.docker.com/compose/trust-model/
- suporte do Next.js: https://nextjs.org/support-policy
- autenticação do Codex: https://developers.openai.com/codex/auth/
- integração programática do Codex: https://developers.openai.com/codex/sdk/
