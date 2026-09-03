# Superlicita

Plataforma privada para pesquisa, memória semântica, inteligência de fornecedores,
acompanhamento de oportunidades e elaboração auditável de documentos de licitações
brasileiras. O núcleo técnico permanece LicitaCore e o gate conversacional é o
Super-Iago.

## O que já existe neste pacote

- API FastAPI protegida por token interno.
- PostgreSQL com pgvector para busca semântica e textual híbrida.
- Redis e Celery para processamento assíncrono.
- MinIO privado para originais e artefatos.
- Ingestão de PDF, DOCX, XLSX, TXT, Markdown e HTML.
- OCR em português para PDF digitalizado.
- Preservação de hash, página, origem e metadados.
- Geração em Markdown, DOCX e PDF, com validação de abertura e renderização do PDF.
- Codex via login ChatGPT/OAuth, sem `OPENAI_API_KEY`.
- Busca curada de editais no PNCP por vários conjuntos de palavras-chave e modalidades.
- Ranking explicável, deduplicação, link oficial, valor, datas e situação temporal das oportunidades.
- Monitores diários do PNCP com palavras-chave, modalidades, horário e toggle liga/desliga.
- Histórico de execuções e destaque das contratações ainda não vistas pelo monitor.
- Catálogo inicial de 15 fontes governamentais e oficiais.
- Matriz inicial de documentos da Administração e de empresas.
- Interface Next.js responsiva e documentação interativa da API.
- Perfil e rota de decisão do Super-Iago para `empresa` e `orgao_publico`.
- WhatsApp como canal principal via `wa-gateway`, com painel web como segundo canal.

## Arquitetura

```mermaid
flowchart TD
    UI[Interface Next.js] --> API[FastAPI]
    API --> DB[(PostgreSQL + pgvector)]
    API --> STORE[(MinIO privado)]
    API --> QUEUE[Redis]
    QUEUE --> WORKER[Workers Python]
    WORKER --> STORE
    WORKER --> DB
    API --> CODEX[Codex App Server]
    API --> GOV[Conectores oficiais]
    CODEX --> DB
```

O Codex não é usado como banco de conhecimento. Ele recebe somente os fatos e trechos recuperados para uma tarefa. A memória permanece local, pesquisável e auditável.

## Implantação no VPS

1. Copie `.env.example` para `.env` e substitua obrigatoriamente `APP_SECRET` e `S3_SECRET_KEY` por valores fortes.
2. Execute `docker compose build`.
3. Faça o login privado do Codex com `make codex-login` e conclua o código de dispositivo no navegador.
4. Confirme com `make codex-status`.
5. Inicie com `docker compose up -d` somente depois dos gates de autenticação e
   isolamento por tenant.
6. Os padrões reservados são `13115` para web, `18110` para API e `19001` para o
   console MinIO, todos vinculados a `127.0.0.1`.

O Compose foi validado no VPS sem iniciar serviços. O frontend teve build de produção
validado. O build integral das imagens ainda deve ocorrer como canário controlado.

Não copie nem versione o arquivo `auth.json`. O volume `codex_auth` deve permanecer privado, com backup criptografado e apenas um fluxo serial de renovação.

## Primeiras chamadas

Saúde:

```bash
curl -H "X-Internal-Token: $APP_SECRET" http://127.0.0.1:18110/api/v1/health
```

Fontes registradas:

```bash
curl -H "X-Internal-Token: $APP_SECRET" http://127.0.0.1:18110/api/v1/sources
```

Consulta PNCP:

```bash
curl -G -H "X-Internal-Token: $APP_SECRET" \
  --data-urlencode "start=2026-09-01" \
  --data-urlencode "end=2026-09-03" \
  --data-urlencode "modality_code=6" \
  --data-urlencode "uf=RJ" \
  http://127.0.0.1:18110/api/v1/opportunities/pncp
```

Busca curada simultânea (cada grupo pode representar uma necessidade diferente):

```bash
curl -H "X-Internal-Token: $APP_SECRET" \
  -H "Content-Type: application/json" \
  -d '{
    "groups": [
      {"name":"Obras", "terms":["manutenção predial","reforma"], "match_mode":"any"},
      {"name":"Climatização", "terms":["ar-condicionado","climatização"], "match_mode":"any"}
    ],
    "start":"2026-06-01",
    "end":"2026-09-03",
    "modality_codes":[4,6,8,9,12],
    "include_closed":false,
    "pages_per_modality":3,
    "page_size":200,
    "limit":50
  }' \
  http://127.0.0.1:18110/api/v1/opportunities/pncp/search
```

A interface interna em `http://127.0.0.1:13115/#busca-pncp` executa até 10 buscas em
uma chamada. Esse endereço serve somente para canário local, não como entrega pública.
Cada linha representa uma busca; termos separados por vírgula funcionam como
sinônimos. O período filtra a **data de publicação no PNCP**. A situação “recebendo
propostas”, “aguardando abertura” ou “encerrada” é calculada pelas datas informadas
pelo portal, enquanto a situação oficial também é preservada.

### Monitoramento diário

Na mesma tela, escolha as palavras-chave, modalidades, UF e horário e use **Criar e ligar**. O monitor executa uma consulta inicial e passa a rodar diariamente no horário de Brasília. O toggle desliga ou religa a rotina sem apagar sua configuração, os números de controle já encontrados ou o histórico. A janela é móvel: por padrão, cada execução pesquisa os últimos 90 dias de publicações, em vez de reutilizar datas antigas.

O serviço `scheduler` do Docker Compose verifica os monitores vencidos a cada cinco minutos. Os endpoints de criação, listagem, toggle, execução manual e histórico ficam sob `/api/v1/opportunities/pncp/monitors`.

Envio de documento:

```bash
curl -H "X-Internal-Token: $APP_SECRET" \
  -F "file=@edital.pdf" \
  http://127.0.0.1:18110/api/v1/documents
```

A documentação OpenAPI fica em `/docs`. Em produção, restrinja essa rota no proxy.

## Princípio de segurança jurídica

O sistema gera minutas e análises assistidas. Ele não substitui agente competente, assessoria jurídica, pregoeiro, comissão, ordenador de despesas ou representante legal da empresa. Toda saída relevante permanece em `needs_review` até aprovação humana.

Consulte [docs/PROJETO_MESTRE.md](docs/PROJETO_MESTRE.md) para o escopo completo e [docs/FONTES_OFICIAIS.md](docs/FONTES_OFICIAIS.md) para a estratégia de conectores.

Para auditar e fundir os repositórios reais do Escriba e do Dr. Iago no VPS, entregue ao LLM interno o arquivo [docs/PROMPT_MESTRE_AUDITORIA_E_FUSAO.md](docs/PROMPT_MESTRE_AUDITORIA_E_FUSAO.md). Ele contém a sequência executável, os artefatos exigidos, os limites de acesso às salas de disputa e os critérios objetivos de conclusão.
