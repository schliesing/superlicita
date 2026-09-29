# Recibo: audio local dentro do Docker

- Host: `vmi3203802.contaboserver.net`.
- Unit: `tts-docker-bridge.socket`, ativo e habilitado.
- Bind: `172.17.0.1:8791`; listener original preservado em `127.0.0.1:8791`.
- Wildcard/IPv6: nenhum listener `0.0.0.0:8791` ou `[::]:8791`.
- Acesso publico IPv4 e IPv6: recusado, `curl` rc 7.
- Health host: HTTP 200 em loopback e bridge.
- Canario real no container: `health=200 synth_bytes=10738 stt_engine=openai-whisper-local transcript_nonempty=true`.
- Persistencia: socket `enabled`; service ativado sob demanda.
- PM2 `tts-local`: nao reiniciado nem reconfigurado.
- Firewall: nao alterado. Hashes pos-check: iptables `6149d18a81b9b26de6fe716e38ea37011d5a78e385bc14f51035f6d91db78990`; ip6tables `584158c69c03a06c4906d22aa5e87dd702f1be75a8c3025101d801da9cec7ae2`.
- Kuma: consumidor existente continua em `127.0.0.1:8791`, sem cutover.
- Rollback: `/root/Superlicita/scripts/rollback-tts-docker-bridge.sh`.

## SHA-256 implantado

- socket: `010d7567825d2e50a1ec27018a103f7d7a9c75ba37943b167c22e9d8e4da5100`
- service: `fa64c53a732c8884b27b07bb3a82795fa454a11e03d0eb33525b6b87fc217239`
- tts-local preservado: `c93f13cb36df864d32d38f125206893b717dd92bb53a5e8d3b079d0761186349`
