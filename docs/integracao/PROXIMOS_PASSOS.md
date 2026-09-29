# Próximos passos do Superlicita

## Tradução dos termos

### Autenticação

É o login. Responde: quem está falando com o Super-Iago?

Exemplo: João, funcionário da Empresa Alfa, manda uma mensagem pelo WhatsApp. O
sistema precisa saber que aquele número pertence ao João e que João pode agir pela
Empresa Alfa.

### Tenant

É a organização dona dos dados. Pode ser uma empresa ou um órgão público.

Exemplo: documentos da Empresa Alfa não podem aparecer para a Empresa Beta. Dados
internos de uma prefeitura não podem entrar na resposta dada a uma licitante. Tenant
é a separação que impede essa mistura.

## O que fazer agora

### 1. Fazer o Super-Iago reconhecer pessoa, organização e modo

Entrada: número do WhatsApp ou sessão web.

Saída:

- pessoa identificada;
- empresa ou órgão identificado;
- modo `empresa` ou `orgao_publico` carregado;
- permissões conhecidas;
- dados isolados daquela organização.

Sem isso, ele pode pesquisar informação pública, mas não deve acessar histórico,
CRM, arquivos privados ou produzir ato em nome de alguém.

### 2. Ligar o Escriba

Criar conexão interna para o Super-Iago:

- listar documentos disponíveis;
- gerar minuta;
- acompanhar processamento;
- baixar DOCX ou PDF;
- converter PDF para Word;
- converter Word para PDF;
- executar OCR, unir, dividir, organizar e comprimir.

O Escriba continua fazendo o trabalho. O Super-Iago entende o pedido, chama a
ferramenta correta e devolve o resultado pelo WhatsApp.

### 3. Ligar pesquisa jurídica e governamental

Transformar as fontes já mapeadas em ferramentas reais:

- PNCP e Compras.gov.br para licitações e preços;
- LexML, Câmara, Senado, Planalto, AGU e TCU para leis, modelos e jurisprudência;
- Portal da Transparência para sanções, contratos e fornecedores;
- Transferegov e Diário Oficial para transferências e publicações.

Ordem técnica: API oficial, Agent Browser, Agent Reach, Playwright e CloakBrowser.

### 4. Ligar CRM e histórico

- Twenty guarda empresas, pessoas, oportunidades e relacionamento;
- RAG encontra documentos, evidências e trabalhos anteriores;
- Superlicita guarda licitação, processo, arquivos, estado e recibos;
- tudo filtrado pela organização e pelo modo de trabalho.

### 5. Conectar ao WhatsApp atual

Manter o `wa-gateway`. Trocar apenas o cérebro chamado por ele:

1. mensagem chega;
2. Super-Iago identifica pessoa, organização e modo;
3. escolhe ferramenta;
4. pede aprovação quando a ação tiver efeito externo;
5. executa uma vez;
6. devolve texto ou arquivo;
7. registra histórico e recibo.

### 6. Criar o painel web

O painel serve para:

- acompanhar trabalhos;
- revisar documentos;
- configurar buscas e alertas;
- ver histórico, arquivos e fontes;
- aprovar ações sensíveis.

WhatsApp continua sendo a entrada principal.

## Ordem recomendada de entrega

1. identidade, organização e modo;
2. Escriba completo;
3. pesquisa oficial;
4. WhatsApp em canário privado;
5. Twenty e RAG;
6. painel web;
7. publicação permanente.

Primeiro resultado útil: pedir pelo WhatsApp uma busca do PNCP ou uma conversão de
PDF para Word, receber o arquivo e ver o trabalho registrado na organização correta.
