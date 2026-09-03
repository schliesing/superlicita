# Projeto mestre - LicitaCore

## 1. Definição do produto

O LicitaCore é um sistema operacional de contratações públicas. A primeira versão é privada e voltada ao proprietário, mas o domínio e o banco já separam organizações para permitir evolução futura sem reescrever o núcleo.

O produto atende dois contextos explicitamente separados:

- **Administração Pública:** planejamento, seleção, contratação, gestão, fiscalização e sanções.
- **Empresas:** descoberta de oportunidades, leitura de edital, decisão de participação, habilitação, proposta, disputa, recurso e execução contratual.

O sistema não deve responder apenas “com base em conhecimento geral”. Ele deve construir uma cadeia verificável: pergunta -> fatos -> busca -> evidências -> minuta -> validações -> revisão -> versão aprovada.

## 2. Domínios funcionais

### Acervo e memória

- Importação em lote e individual.
- Deduplicação por SHA-256.
- Extração preservando páginas, títulos e tabelas.
- OCR de PDFs digitalizados.
- Segmentação estrutural com sobreposição controlada.
- Embeddings locais e busca lexical em português.
- Versionamento, vigência e relacionamento entre documentos.

### Pesquisa normativa e jurisprudencial

- Pesquisa federada em fontes oficiais.
- Filtros por esfera, órgão, tipo de ato, assunto, período e vigência.
- Captura do inteiro teor e não apenas da ementa.
- Identificação de alteração, revogação e conflito.
- Dossiê de pesquisa exportável com todas as referências.

### Inteligência de oportunidades

- PNCP e Compras.gov.br como fontes iniciais.
- Pesquisa PNCP por até 10 grupos de palavras-chave em uma chamada, atravessando várias modalidades.
- Curadoria determinística por aderência textual, vigência da janela de propostas, atualidade e completude.
- Deduplicação por número de controle, link oficial da contratação, valor, datas, localização e justificativas do ranking.
- Monitores persistentes com janela móvel, horário de Brasília, execução inicial, toggle liga/desliga e histórico de novidades.
- Perfis salvos por CATMAT/CATSER, palavras, região, modalidade, valor e prazo.
- Deduplicação da mesma contratação publicada em fontes distintas.
- Pontuação explicável de aderência, risco e esforço documental.
- Alertas sem decisão automática de participação.

### Inteligência de empresas e CNPJ

- Espelho local dos dados abertos da Receita Federal.
- Consulta cadastral, CNAE, matriz/filiais, quadro societário e Simples.
- Cruzamento com contratos públicos e sanções públicas.
- Dossiê com data de atualização de cada fonte.
- Certidões tratadas como documentos com validade, nunca como estado permanente.

### Produção documental

- Questionário específico por artefato.
- Seleção de modelo oficial vigente.
- Recuperação de evidências por seção.
- Geração estruturada com citações e campos pendentes.
- Validação de completude, coerência interna e aderência ao modelo.
- Exportação em Markdown, DOCX e PDF.
- Histórico de versões e trilha de aprovação.

## 3. Decisões arquiteturais

| Decisão | Escolha inicial | Motivo |
| --- | --- | --- |
| Implantação | Docker Compose em VPS privado | Operação simples e reversível |
| Backend | FastAPI/Python | Ecossistema forte para documentos, dados e IA |
| Banco | PostgreSQL 16 + pgvector | Metadados relacionais e vetores no mesmo controle transacional |
| Fila | Redis + Celery | OCR, ingestão e sincronizações são tarefas longas |
| Arquivos | MinIO privado | Compatível com S3 e adequado a originais e versões |
| Interface | Next.js | Base para painel responsivo e futura autenticação multiusuário |
| Embeddings | Modelo multilíngue local | Pesquisa não consome cota externa e mantém o acervo no VPS |
| Geração | Codex com login ChatGPT | Adequado ao uso privado decidido pelo proprietário |
| Evidência | Trecho + página + arquivo + hash | Reprodutibilidade e revisão humana |

## 4. Limite do OAuth do Codex

O login ChatGPT/OAuth é aceitável neste desenho porque o ambiente é privado, confiável e operado pelo titular da conta. O sistema chama o Codex localmente pelo SDK/App Server, em sandbox de leitura, e preserva a sessão em volume restrito.

Essa autenticação não deve ser:

- exposta a usuários externos;
- copiada para containers de clientes;
- compartilhada entre máquinas concorrentes;
- tratada como autenticação dos usuários do LicitaCore;
- utilizada para transformar a assinatura pessoal em API pública.

Se o produto passar a atender terceiros diretamente, a camada `CodexProvider` deve ser substituída por credencial empresarial apropriada antes da abertura do serviço.

## 5. Confiabilidade jurídica

Cada resposta precisa informar:

- fonte oficial e URL canônica;
- data de publicação e data de coleta;
- vigência conhecida;
- página ou trecho exato;
- natureza da fonte: norma, jurisprudência, orientação, modelo ou documento do caso;
- eventuais conflitos e lacunas.

Os seguintes estados não podem ser inferidos: regularidade fiscal, ausência de sanção, validade de certidão, vigência de norma, tempestividade ou atendimento de habilitação. Todos exigem evidência atual e contextual.

## 6. Ordem de evolução

### Marco A - Fundação operacional

Ingestão, OCR, RAG híbrido, catálogo de fontes, PNCP, Codex OAuth e exportação. É o conteúdo deste pacote.

### Marco B - Fluxos especializados

Questionários e validadores para ETP, TR, edital, análise de edital, proposta, impugnação e recurso. Sincronização AGU/MGI e TCU com detecção de versões.

### Marco C - Dados empresariais

Carga incremental da base CNPJ, sanções, histórico de contratos e dossiê de fornecedor. Controle de validade de certidões.

### Marco D - Operação contínua

Perfis de oportunidade, alertas, agenda de prazos, quadro de processos e monitoramento de fontes.

### Marco E - Comercialização

Autenticação individual, RBAC, segregação validada por tenant, faturamento, limites, termos, backup por cliente e substituição da autenticação pessoal do Codex.
