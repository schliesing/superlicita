Revise a autorização final do corte descrito no plano, considerando a evidência de canário incorporada ao fim do documento.

Responda somente JSON com `verdict`, `blocking_findings`, `non_blocking_notes` e `required_checks`. `verdict` deve ser `PASS` ou `FAIL`.

Exija commit e imagem imutáveis, backup restaurável, canário completo, produção anterior ainda saudável, rollback automático, bind loopback, integridade SQLite e teste completo da ponte após o corte. Qualquer lacuna deve produzir `FAIL`.
