# Registro de validação

Data: 2026-09-03

## Verificações concluídas

- Todos os módulos Python foram analisados pelo compilador sem erro de sintaxe.
- Serviços puros de extração de texto e segmentação foram executados com casos de teste e passaram.
- Os dois catálogos YAML foram carregados e tiveram sua estrutura validada.
- O modelo multilíngue escolhido consta no catálogo do FastEmbed e possui dimensão 384.
- Os endpoints iniciais do PNCP foram conferidos no manual oficial de consultas.
- A busca curada do PNCP possui testes para normalização, link oficial, janela temporal, exclusão de encerradas e modo de correspondência obrigatória.
- O agendamento diário possui testes de conversão do horário de Brasília para UTC e avanço correto para o dia seguinte.
- Os arquivos de configuração não contêm credencial real.
- A API exige token interno e as portas do Compose estão limitadas ao host local.
- PDFs gerados recebem marca de minuta, são reabertos por `pypdf` e renderizados por Poppler antes de armazenamento.

## Limite do ambiente de validação

O ambiente de preparação não possui Docker e bloqueou a instalação externa das dependências. Por isso, não foi possível construir as imagens ou executar o teste integrado com PostgreSQL, Redis, MinIO, modelo de embeddings e login OAuth. O primeiro `docker compose build` deve ser observado no VPS; qualquer erro dessa etapa será de integração/dependência, não de sintaxe já verificada.

## Critério para considerar o VPS saudável

1. `docker compose build` termina sem erro.
2. `make codex-login` e `make codex-status` confirmam login ChatGPT.
3. Todos os serviços ficam `healthy` ou `running`.
4. O smoke test retorna sucesso.
5. Um PDF digital e um PDF digitalizado chegam ao estado `ready`.
6. Uma busca retorna trechos com páginas corretas.
7. Um artefato gera MD, DOCX e PDF, e os três arquivos podem ser baixados.
