# Plano de deploy: ponte Escriba do Super-Iago

Data: 2026-09-04
Coordenador e rollback owner: Codex
Autoridade explicita: Rafa determinou nesta conversa: "entao construa tudo para que tudo que eu pedi funcione". O pedido inclui o sistema em container Docker no VPS, absorcao funcional do Escriba e execucao real pelo Super-Iago. Isso autoriza o deploy reversivel deste servico no escopo descrito abaixo.

## Alvo e limite

- Host: `vmi3203802.contaboserver.net`.
- IPv4 publico: `5.189.156.236` na interface `eth0`.
- Tailscale: `100.81.185.107`.
- Servico: `escriba-v2-escriba-api-1`.
- Compose: `/root/escriba-v2/docker-compose.yml`, somente servico `escriba-api`.
- Bind atual e futuro: `127.0.0.1:8090`.
- Dados persistentes: `/root/escriba-v2/data`, `/root/escriba-v2/uploads` e `/root/escriba-v2/logs` permanecem montados sem migracao.
- Fonte candidata: `schliesing/escriba-v2` `main`, commit `f7a775e48e520d8414cad3f5da5f019e176fa071`.
- Imagem candidata: `escriba-v2:super-iago-f7a775e`.
- ID imutavel da imagem candidata apos canario: `sha256:86d0643132bdffd2233816332a652c3fd997b9c46a6ecac0c620a880fd098c4a`.
- Excluidos: Nginx, DNS, firewall, outros containers, schemas, dados e autenticacao de usuario.
- Sessoes e locks: lock exclusivo `/run/lock/escriba-super-iago-deploy.lock`; nenhuma outra sessao pode operar o corte.

## Estado anterior e backup

- Imagem atual e rollback: `sha256:a446bc42aa3bf8459ed2e32e3812b935c7984d7425dff3de173b10fa4c795675`.
- Tag restauravel: `escriba-v2:rollback-superiago-20260903`, confirmada apontando para a imagem atual.
- Backup SQLite: `/root/vps-ops/backups/escriba-super-iago-deploy-20260904T0145/escriba.db.before`.
- SHA-256 do backup: `f3e9b9213ec2f2f8fffc3cecd4b8c0c44bc4312a059f9e6b7544e5d2713ca88f`.
- `PRAGMA integrity_check` passou no backup e em restore isolado em `/dev/shm`.
- Backup do compose: mesmo diretorio, SHA-256 `7faa76f594ba070c231b86c79027a58c5a4fc850e839549e029a43f7ab0aa046`.
- Diretorio modo `0700`; arquivos modo `0600`; owner `root:root`.

## Banco e rede

- Banco aplicavel: SQLite real permanece montado. Nao existe migracao de schema. Integridade e validada antes e depois do corte. O backup nao sera restaurado automaticamente porque isso poderia apagar trabalho legitimo posterior.
- Rede aplicavel: canario usa somente `127.0.0.1:18095`; porta confirmada livre. Producao deve permanecer somente em `127.0.0.1:8090`. Nenhuma regra de firewall, rota ou vhost muda.

## Canario limitado

`scripts/run-escriba-super-iago-canary.sh`:

- confere commit exato e porta livre;
- constroi imagem candidata;
- confirma `libreoffice`, `tesseract` e `pdftoppm` dentro da imagem;
- inicia um container removivel sem volume de producao, com filesystem read-only, tmpfs, 2 CPUs, 2 GB de RAM, limite de PIDs e capacidades removidas;
- usa arquivo de ambiente temporario em `/dev/shm`, modo `0600`, destruido ao final;
- seleciona `ESCRIBA_PDF_ENGINE=local` somente no canario isolado;
- valida health, rejeicao sem token, catalogo autenticado, rotacao de PDF, Word para PDF, PDF para Word e OCR;
- remove o container e prova fechamento da porta;
- nao reinicia nem acessa dados do container de producao.

O cutover preserva o motor atual do Escriba em producao. Stirling continua sendo o padrao durante a janela de observacao; o motor local nao e promovido como default neste corte.

## Cutover e stop point

Depois do canario PASS e de nova revisao independente:

1. `scripts/deploy-escriba-super-iago.sh` confere imagem atual, health, bind e integridade SQLite.
2. Reponta `escriba-v2:latest` para a candidata.
3. Recria somente `escriba-api`, sem build e sem dependencias.
4. Confere ID da imagem, health, bind loopback e HTTP.
5. Executa novamente todos os testes da ponte contra `127.0.0.1:8090`.
6. Confere integridade SQLite e registra Bordo no mesmo minuto da recriacao.

STOP e rollback automatico se houver imagem divergente, health falho, bind diferente de loopback, erro HTTP, falha de conversao, falha de OCR ou integridade SQLite diferente de `ok`.

## Rollback

`scripts/rollback-escriba-super-iago.sh` reponta `latest` para a imagem anterior, recria somente `escriba-api`, confirma imagem, health, bind, HTTP e integridade SQLite e registra Bordo. O `.env` e os volumes nao sao alterados pelo deploy e permanecem intactos.

Restaure o backup SQLite somente se houver corrupcao comprovada e depois de interromper escritores. O deploy nao executa schema nem altera dados por desenho.

## Evidencia de codigo

- PR `#24`: ponte e motor documental, CI `33826391121` verde, merge `0ea3312`.
- PR `#26`: Poppler na imagem de producao, CI `33826860760` verde, merge `bbfa770`.
- PR `#28`: perfil gravavel e ambiente isolado do LibreOffice, CI `33827727603` verde, merge `f7a775e`.
- Suite local do Escriba: 126 testes passaram.
- Canario completo da imagem `f7a775e`: PASS, com cleanup e producao intocada.
