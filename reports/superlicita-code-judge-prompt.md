Revise as mudanças do Superlicita para promoção em produção.

Responda somente JSON com `verdict` e `summary`. `verdict` deve ser `PASS` ou `FAIL`.

Bloqueie se houver:

- mentira de readiness ou status estático para integração externa;
- segredo no código, saída ou URL;
- conexão a loopback do host para Dr. IAGO, Escriba ou Twenty;
- quebra de compatibilidade do proxy web ou API;
- busca PNCP sem fallback, sem limite ou com parâmetro não suportado;
- rota que execute integração indisponível como `ready`;
- ausência de teste para fallback, status fail-closed ou contrato PNCP;
- bind público, volume destrutivo ou rollback que apague dados.
