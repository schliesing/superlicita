# Navegadores do Super-Iago

Verificação: 2026-09-03

## Ordem

1. API oficial.
2. Agent Browser.
3. Agent Reach.
4. Playwright com Chrome.
5. Playwright com CloakBrowser.

O fallback só acontece após falha registrada. CAPTCHA, MFA, assinatura, protocolo,
envio, homologação e publicação não justificam contorno automático.

## Agent Browser

- fonte: `vercel-labs/agent-browser`;
- versão avaliada: `0.36.0`, tag `v0.36.0`;
- commit: `eb05921bad874cd2a1b4fa5d1149f1ed26576cae`;
- binário Linux x64: `/root/labs/agent-browser-runtime/agent-browser-linux-x64`;
- SHA-256: `56d15181e51e00213f907fcf39707cfc76bfa804ff20f5a9373661c73f96de5e`;
- canário: abriu o PNCP, produziu snapshot interativo e fechou a sessão;
- estado: quarentena até revisão em 2026-09-13;
- restrição: sem daemon, cron, PM2, proxy, credencial ou dependência no container.

A versão global antiga foi preservada. A promoção depende de estabilidade nos portais
alvo, isolamento, fechamento, memória, latência e ganho operacional sobre Playwright.

## Agent Reach

Fallback intermediário para leitura e pesquisa sem interação. O diagnóstico de
03/09/2026 confirmou Jina Reader ativo e Exa desativado. Portanto:

- tenta extrair a página pública pelo Jina Reader;
- não substitui navegador em login, clique, formulário, upload ou sessão;
- se interação for necessária, segue para Playwright;
- usa API ou conector GitHub autenticado antes do Agent Reach.

## Playwright

O wrapper instalado em `/root/.codex/skills/playwright/scripts/playwright_cli.sh`
respondeu corretamente. Ele é o primeiro fallback e usa contexto isolado por trabalho.

## CloakBrowser

- wrapper: `0.5.10`;
- Chromium: `146.0.7680.177.5`;
- executável: `/root/.cloakbrowser/chromium-146.0.7680.177.5/chrome`;
- lançamento: validado;
- estado: fallback técnico do Playwright.

Fontes do Windows e Office não estão instaladas no CloakBrowser. Isso não bloqueia
navegação, mas impede usar esse navegador como prova final de fidelidade tipográfica.

## Controle por trabalho

- allowlist de domínios;
- sessão exclusiva;
- limite de saída;
- conteúdo tratado como não confiável;
- downloads com hash;
- mutações negadas por padrão;
- aprovação humana vinculada quando necessária;
- fechamento em `finally`;
- recibo com URL inicial, URL final, backend, ações, falha anterior e arquivos.
