# Canario invalido e rollback: tts-docker-bridge

- Primeira instalacao: socket ativado somente em `172.17.0.1:8791`.
- Falha de evidencia: `docker exec` foi chamado sem `-i`; o Python recebeu stdin vazio, saiu 0 e nao executou as assercoes.
- Stop point aplicado: ponte desabilitada, service parado, units removidos e daemon recarregado.
- Estado restaurado: somente `127.0.0.1:8791` escutando e health local HTTP 200.
- Correcao: usar `docker exec -i` e exigir a linha de recibo com health, bytes sintetizados, engine STT e transcricao nao vazia.

## Segunda ativacao

- O canario executou as assercoes e recebeu `Connection refused` ao acessar `host.docker.internal:8791`.
- Mecanismo: `BindToDevice=docker0` aceitava o teste feito no host, mas recusava o pacote do container, que chega pela bridge Compose `br-*` com origem `192.168.208.0/20`.
- Rollback automatico executado outra vez; socket/service ausentes, somente `127.0.0.1:8791` escutando.
- Correcao: manter o bind de IP exato `172.17.0.1:8791` e remover somente `BindToDevice`; isso nao cria wildcard nem IPv6.
