# Falha de verificacao: smoke do wa-gateway

- Testes Node: 4/4 passaram.
- Smoke inicial: 2/6 passaram.
- Mecanismos: script executava o codigo de `/root/wa-gateway` em vez do worktree, usava espera fixa de 1,3 s e o worktree nao tinha sua propria copia de `node_modules`.
- Correcao: resolver a raiz pelo caminho do script, reutilizar as dependencias instaladas sem duplica-las, injetar somente os dois segredos requeridos no processo de teste, aguardar health com limite de 10 s e imprimir o log quando falhar.
- Prova exigida: `npm test` no worktree com 4 testes Node e 6 smokes aprovados.
