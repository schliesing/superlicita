# Recibo do canario: ponte Escriba do Super-Iago

## Tentativa 1

- Fonte: `bbfa77034295a87838f5766e350da054316e9eb1`.
- Imagem: `escriba-v2:super-iago-bbfa770`.
- Bind: `127.0.0.1:18095`.
- Resultado: FAIL antes do deploy.
- Health, autenticacao, catalogo e rotacao de PDF passaram.
- Word para PDF retornou HTTP 502.
- Reproducao isolada mostrou LibreOffice exit 77: o usuario sem privilegio tentou criar o perfil em `/home/escriba`, indisponivel no filesystem read-only.
- Container temporario removido; porta `18095` fechada; dados e container de producao intocados.

## Correcao

- Issue Escriba `#27` e PR `#28`.
- LibreOffice passa a usar perfil, HOME, TMPDIR e diretorios XDG dentro do diretorio temporario gravavel.
- Subprocesso recebe ambiente minimo e nao herda segredos do servico.
- Regressao dedicada adicionada.
- Suite local: 126 testes passaram; Ruff e `git diff --check` passaram.

## Nova promocao

O candidato so pode ser reconstruido depois de CI verde e merge da PR `#28`. O canario completo deve ser repetido antes de qualquer cutover.

## Tentativa 2

- Fonte: `f7a775e48e520d8414cad3f5da5f019e176fa071`, apos merge da PR `#28`.
- Imagem: `escriba-v2:super-iago-f7a775e`.
- ID imutavel: `sha256:86d0643132bdffd2233816332a652c3fd997b9c46a6ecac0c620a880fd098c4a`.
- Tamanho: `273298808` bytes.
- Resultado: PASS.
- Health, rejeicao sem token, catalogo autenticado, rotacao de PDF, Word para PDF, PDF para Word e OCR passaram.
- Container temporario removido e porta `127.0.0.1:18095` fechada.
- Producao permaneceu na imagem `sha256:a446bc42aa3bf8459ed2e32e3812b935c7984d7425dff3de173b10fa4c795675`, saudável e sem restart.
