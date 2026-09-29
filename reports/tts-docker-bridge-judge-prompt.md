Revise a mudanca operacional proposta como revisor independente antes da mutacao.

Objetivo: permitir que containers Docker acessem o Whisper/Piper existente sem abrir a porta 8791 publicamente.

Verifique:

1. alvo e autoridade estao limitados;
2. rollback e stop point sao executaveis;
3. bind esta restrito a 172.17.0.1;
4. units systemd sao coerentes e nao alteram o processo tts-local existente;
5. canario prova health, listener e audio dentro do container;
6. nao existe dependencia de banco ou segredo.

Responda somente com JSON valido:

{"verdict":"PASS|FAIL","reasons":["..."],"required_changes":["..."]}
