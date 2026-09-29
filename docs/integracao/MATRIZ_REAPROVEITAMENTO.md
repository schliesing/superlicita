# Matriz de reaproveitamento

Verificação local: 2026-09-03

## Superlicita

Responsabilidade:

- núcleo de oportunidades, fontes, processos, documentos e evidências;
- painel web;
- contratos de ferramentas consumidos pelo Super-Iago;
- auditoria de cada trabalho.

Aproveitar da base recebida:

- FastAPI e workers;
- busca curada do PNCP;
- monitores;
- ingestão e RAG híbrido;
- registro de fontes;
- modelos de documento e artefato.

Corrigir antes de publicação:

- autenticação e multitenancy;
- proxy Next.js;
- dependências e imagens fixadas;
- upload seguro;
- portas do Compose;
- testes de integração e isolamento.

## Dr. IAgo

Evolução: Super-Iago.

Aproveitar:

- entrada principal pelo WhatsApp;
- análise de intenção;
- pesquisa jurídica, web e PNCP;
- cross-reference e reconsideração;
- memória por telefone;
- alertas;
- análise de edital;
- dossiê de CNPJ.

Migrar:

- regras de negócio para ferramentas tipadas do Superlicita;
- identidade visual e textual para Super-Iago;
- histórico para tenant, organização, processo e modo;
- chamadas diretas para adapters auditáveis.

Preservar durante o strangler:

- endpoint `POST /agent/message`;
- contrato atual do wa-gateway;
- fallback e rollback do runtime.

## Escriba

Responsabilidade: motor documental canônico.

Aproveitar:

- tipos, campos e moldes DOCX;
- geração assíncrona;
- renderização fiel;
- OCR e extração;
- qualidade e revisão;
- catálogo de ferramentas PDF;
- conversões, união, divisão, organização e compressão;
- quota, cobrança, progresso e observabilidade.

Mudança necessária:

- API interna serviço a serviço para Super-Iago;
- conta e tenant explícitos;
- idempotência;
- streaming ou URL assinada;
- recibo com hashes e custo.

Não reutilizar cookie ou JWT pessoal.

## Twenty CRM

Responsabilidade:

- empresas;
- pessoas;
- relacionamento;
- oportunidades comerciais;
- histórico resumido de trabalhos.

Não mover para o Twenty:

- chunks de RAG;
- documentos integrais;
- estado detalhado da licitação;
- evidências jurídicas;
- credenciais governamentais.

## wa-gateway

Responsabilidade:

- webhook oficial da Meta;
- mídia;
- entrega ao agente;
- segredo entre gateway e agente.

Super-Iago deve manter o contrato atual no primeiro corte. Mudança de rota ocorre
por canário e rollback.

## licitatech-accounts

Responsabilidade:

- identidade;
- organizações;
- entitlements;
- planos e cobrança;
- tokens de serviço.

Superlicita não deve criar segundo cadastro de clientes.

## RAG

Fontes:

- base jurídica e histórico do Dr. IAgo em Qdrant;
- chunks documentais do Superlicita em pgvector;
- metadados de trabalhos no Twenty.

Decisão:

- contrato único de recuperação;
- isolamento por tenant, modo e processo;
- benchmark antes de escolher motor principal;
- não duplicar o mesmo corpus sem necessidade;
- resposta sempre vinculada a evidência.
