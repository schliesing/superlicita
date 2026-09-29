# Navegação controlada

## Ordem obrigatória

1. Agent Reach para pesquisa e coleta pública.
2. browser-use para navegação autônoma.
3. CloakBrowser quando houver incompatibilidade técnica.
4. browser-harness para perfil previamente autorizado.
5. Playwright com Chrome para automação roteirizada e teste.

Agent Browser está instalado, mas permanece fora da cadeia de produção durante a
quarentena obrigatória. Depois da aprovação, pode ser reavaliado como navegador
primário do Super-Iago.

Desça um nível somente após falha registrada do nível anterior. CloakBrowser é
fallback para incompatibilidade ou bloqueio técnico, não mecanismo para contornar
controle de acesso.

## Agent Browser

- fixe uma versão aprovada;
- use sessão exclusiva por trabalho;
- defina `AGENT_BROWSER_ALLOWED_DOMAINS`;
- defina `AGENT_BROWSER_CONTENT_BOUNDARIES=1`;
- limite `AGENT_BROWSER_MAX_OUTPUT`;
- use política de ação negando downloads executáveis e mutações;
- abra, faça snapshot, interaja por referência e feche a sessão.

Exemplo de leitura:

```bash
AGENT_BROWSER_ALLOWED_DOMAINS=pncp.gov.br,www.gov.br \
AGENT_BROWSER_CONTENT_BOUNDARIES=1 \
agent-browser --session super-iago-pncp open https://www.gov.br/pncp/pt-br
agent-browser --session super-iago-pncp snapshot -i -c
agent-browser --session super-iago-pncp close
```

## Agent Reach

Fallback de leitura e pesquisa, não de interação. Use o backend ativo indicado por
`agent-reach doctor --json`.

- página pública: Jina Reader;
- busca ampla: Exa, somente quando o doctor indicar backend ativo;
- GitHub: usar API ou conector autenticado disponível antes do Agent Reach;
- registrar URL final e backend usado;
- não usar para login, clique, formulário, upload ou sessão autenticada.

Se o trabalho exigir interação, registre Agent Reach como não aplicável e passe ao
Playwright. Na verificação de 03/09/2026, Jina Reader estava ativo e Exa estava
desativado.

## Playwright

- use contexto novo por trabalho;
- bloqueie navegação fora dos domínios permitidos;
- não persista cookies por padrão;
- capture URL final e conteúdo principal;
- feche página, contexto e navegador em `finally`.

## CloakBrowser

Use o executável fornecido por `cloakbrowser info` como `executable_path` do
Playwright. Não invoque navegador adicional quando Playwright comum funcionar.

## Falhas que justificam fallback

- navegador primário indisponível;
- erro de renderização comprovado;
- seletor inacessível após snapshot novo;
- bloqueio técnico que não seja CAPTCHA, MFA ou proibição de acesso;
- incompatibilidade do Chrome padrão com o portal.

## Recibo

Cada navegação grava:

- `job_id`;
- backend usado;
- backend anterior e falha resumida;
- modo operacional;
- URL inicial e URL final;
- domínios permitidos;
- horário de início e fim;
- ações realizadas;
- arquivos baixados com SHA-256;
- aprovação humana associada, quando aplicável;
- status de fechamento da sessão.
