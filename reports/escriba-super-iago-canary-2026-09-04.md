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
