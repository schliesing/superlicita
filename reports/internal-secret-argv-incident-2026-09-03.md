# Incidente: segredo interno em argumento de processo

- Componente: verificacao do canario Superlicita.
- Falha: o header de autenticacao foi montado por substituicao de comando no argumento do `curl`.
- Exposicao observada: o valor nao apareceu no stdout, mas pode ter ficado visivel temporariamente no argv do processo.
- Classificacao: segredo comprometido por politica.
- Correcao: rotacionar `SUPERLICITA_APP_SECRET` no cofre e validar autenticacao de dentro do container, lendo `APP_SECRET` do ambiente sem imprimir ou passar no argv.
- Regressao: `scripts/canary-internal-auth.sh`.

## Tentativa de rotacao e rollback

- A primeira tentativa recifrou o cofre, mas parou antes de recriar containers porque o gate comparou 306 variaveis com 381 linhas nao vazias.
- O rollback reinstalou imediatamente o backup cifrado antes de qualquer consumidor ser reiniciado.
- Prova do estado restaurado: cofre ativo e backup com SHA-256 identico; auth 200/401; audio e Whisper passaram; fingerprint do banco permaneceu identico.
- Correcao: substituir a contagem de linhas pela contagem de 306 entradas e pelo SHA-256 dos nomes ordenados.
