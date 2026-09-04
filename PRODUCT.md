# Produto

<!-- impeccable:product-schema 1 -->

## Plataforma

web

## Usuário

Rafa é o usuário inicial. Ele trabalha em duas posições: consultor de empresas que participam de licitações e profissional de órgão público. O modo empresa busca oportunidades, analisa riscos e prepara participação. O modo órgão público pesquisa fundamentos, planeja contratações e produz documentos oficiais.

## Propósito

Super-Iago é o gate operacional único para pesquisa e execução de trabalho em contratações públicas. Recebe pedidos pela interface web ou WhatsApp, entende linguagem natural, escolhe a ferramenta correta, executa e devolve resultado utilizável com fontes.

## Posicionamento

O produto combina conhecimento de licitações brasileiras com execução real: pesquisa PNCP e fontes oficiais, memória RAG, documentos DFD/ETP, ferramentas do Escriba, dossiês e comunicação multimodal. Não é apenas um chat que explica o que fazer.

## Contexto operacional

- Uso diário pelo Rafa em desktop, celular e WhatsApp.
- Dois modos explícitos: empresa e órgão público.
- Termos essenciais: UASG, pregão, concorrência, dispensa, DFD, ETP, ata de registro de preços, SINAPI, PNCP, Compras.gov.br, AGU e TCU.
- Arquivos de entrada e saída incluem PDF, DOCX, imagens, planilhas e áudio.
- O sistema roda em Docker no VPS e preserva o Dr. Iago atual durante a migração.

## Capacidades e restrições

- Pesquisa licitações e documentos oficiais com links, datas, valores, modalidade, órgão e UASG.
- Pesquisa jurisprudência do TCU, legislação e modelos da AGU com fontes citáveis.
- Produz DFD e ETP por entrevista guiada até reunir informações suficientes.
- Executa ferramentas do Escriba, incluindo Word para PDF e PDF para Word editável.
- Recebe e envia áudio pelo WhatsApp usando Whisper e TTS locais.
- Autenticação de usuário e multitenancy comercial ficam para fase futura. Segredos entre serviços continuam obrigatórios.
- Agent Browser permanece em quarentena até aprovação. Agent Reach, Playwright e CloakBrowser são os fallbacks autorizados.
- Toda minuta exige revisão humana antes de uso oficial.

## Compromissos de marca

- Nome público: Super-Iago.
- Voz: direta, operacional, competente e sem formalidade vazia.
- A interface deve mostrar trabalho executável, fontes e estado, sem promessas comerciais inventadas.

## Evidências disponíveis

- Implementação e testes do Superlicita neste repositório.
- Capacidades existentes em `/root/driago`, `/root/escriba-v2`, `/root/tts-local` e `/root/wa-gateway`.
- Integrações públicas validadas com PNCP, TCU, AGU, Planalto, BrasilAPI e SearXNG.
- Não há depoimentos, métricas de clientes ou prova de receita autorizados para publicação.

## Princípios do produto

1. Executar antes de explicar.
2. Fonte oficial e rastreabilidade em toda resposta factual.
3. Perguntar somente o que falta para concluir a tarefa.
4. Reutilizar infraestrutura local antes de gastar com serviço externo.
5. Preservar o sistema atual até o substituto provar paridade em canário.

## Acessibilidade e inclusão

Interface responsiva, navegável por teclado, com contraste mínimo WCAG AA, estados explícitos e linguagem em português brasileiro.
