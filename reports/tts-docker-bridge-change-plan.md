# Plano de mudanca: ponte Docker do tts-local

Data: 2026-09-04
Autor: Codex
Autoridade: pedido do Rafa para o Super-Iago funcionar em Docker com audio

## Alvo e limite

- Host: `vmi3203802.contaboserver.net`, IPv4 publico `5.189.156.236`.
- Servico existente: `tts-local`, PM2 id 4, `127.0.0.1:8791`.
- Novo bind: somente `172.17.0.1:8791`, interface `docker0`.
- Destino do proxy: `127.0.0.1:8791`.
- Consumidor canario: `superlicita-canary-api-1`.
- Coordenador e owner do rollback: Codex nesta sessao.
- Banco: N/A. A mudanca nao abre, consulta nem altera banco.
- Rede: aplicavel. Nao autoriza bind wildcard, IPv6 nem exposicao publica.
- Fora do escopo: codigo e processo PM2 do `tts-local`, firewall publico, DNS e outros servicos.

## Estado e backup

- Nao existem `tts-docker-bridge.socket` nem `tts-docker-bridge.service`; a ausencia fica registrada no backup pre-mudanca.
- Backup vigente: `/root/vps-ops/backups/tts-docker-bridge-20260904T0020`, com manifesto, hashes e copia dos units revisados. Retencao minima: 30 dias.
- O arquivo `/root/tts-local/start.sh` permanece intacto; hash pre-mudanca: `c93f13cb36df864d32d38f125206893b717dd92bb53a5e8d3b079d0761186349`.
- Teste de restore isolado: `systemd-analyze verify` nas copias do backup, sem instalar ou habilitar o socket.
- Restauracao do estado anterior: `/root/Superlicita/scripts/rollback-tts-docker-bridge.sh` remove somente units sem drift, recarrega systemd e prova health local 200.

## Mutacao limitada

1. Confirmar `docker0` em `172.17.0.1/16` e ausencia dos units.
2. Instalar os dois units revisados com modo `0644`.
3. Criar socket systemd no endereco exato `172.17.0.1:8791`. Nao usar `BindToDevice`: os containers de redes Compose chegam por bridges `br-*`, embora o destino seja `172.17.0.1`.
4. Criar servico `systemd-socket-proxyd 127.0.0.1:8791`, maximo de 8 conexoes.
5. Validar os units com `systemd-analyze verify` sem warnings.
6. Recarregar systemd e habilitar somente o socket.

## Canario e criterios

- `curl --max-time 10 http://127.0.0.1:8791/health` continua HTTP 200.
- `/root/Superlicita/scripts/canary-tts-docker-bridge.sh` executa dentro de `superlicita-canary-api-1`, com timeout de 240 s, e prova health, sintese via Super-Iago e transcricao local sem gravar fixture persistente.
- `ss -ltnp '( sport = :8791 )'` mostra somente `127.0.0.1:8791` e `172.17.0.1:8791`, nunca `0.0.0.0` ou `[::]`.
- `nft list ruleset` e `ip6tables -S` sao apenas lidos para comprovar que firewall nao foi alterado; o bind nao existe no IPv6.
- Stop point: qualquer listener wildcard, falha do health local, unit invalido ou canario de audio falho exige rollback imediato.

## Rollback executavel

```bash
/root/Superlicita/scripts/rollback-tts-docker-bridge.sh
```

## Prova de dominios nao alterados

- Banco: os units e scripts nao possuem cliente, URL, porta ou credencial de banco.
- Segredos: nenhum valor e lido pelo proxy; o canario usa `APP_SECRET` ja presente no ambiente do container e nao o imprime.
- PM2: `tts-local` nao e reiniciado nem reconfigurado.
- Firewall e DNS: somente leitura no pos-check; nenhuma regra ou registro e alterado.
- Consumidores encontrados: Kuma consulta `127.0.0.1:8791`; Superlicita usa `host.docker.internal:8791`. O consumidor local permanece no listener original.
