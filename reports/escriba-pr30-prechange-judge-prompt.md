Revise este plano operacional antes de qualquer canário ou corte do Escriba em produção.

Responda somente JSON com os campos `verdict`, `blocking_findings`, `non_blocking_notes` e `required_checks`. `verdict` deve ser `PASS` ou `FAIL`.

Critérios:

1. Autoridade e alvo são claros e limitados.
2. Backup é restaurável, possui hash e não exige exposição de segredo.
3. Canário é isolado e não usa dados de produção.
4. Rollback restaura imagem, health, bind e integridade.
5. Stop point bloqueia divergência de commit, imagem, lock, rede, banco, canário ou revisão.
6. Produção pública do Escriba e default Stirling permanecem compatíveis.
7. Nenhum segredo aparece no plano.
