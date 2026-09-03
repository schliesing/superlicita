# Segurança, privacidade e qualidade

## Ameaças tratadas

- **Injeção de prompt em documentos:** fontes são delimitadas como evidência não confiável; comandos encontrados nelas são ignorados.
- **Vazamento de OAuth:** credenciais ficam fora do repositório, em volume privado, nunca retornadas pela API.
- **Exposição pública do Codex:** não existe rota que repasse prompts livres diretamente ao agente.
- **Mistura entre organizações:** todas as entidades de domínio possuem `tenant_id`; antes de comercializar, testes de isolamento e RLS serão obrigatórios.
- **Documento falso ou alterado:** hash SHA-256 e original imutável acompanham a extração.
- **Conclusão sem prova:** a geração exige evidências numeradas e registra lacunas.
- **PDF malicioso ou excessivo:** MIME real, limite de tamanho, limite de páginas, processamento em worker e sem execução de conteúdo incorporado.

## Controles antes de uso em produção

- Gerar segredos aleatórios fortes.
- HTTPS obrigatório no proxy reverso.
- Firewall permitindo apenas 80/443 e administração por canal seguro.
- Backup criptografado de PostgreSQL e MinIO.
- Logs sem conteúdo integral de documentos ou tokens.
- Atualizações mensais de imagens e dependências.
- Monitoramento de espaço, fila, falhas de OCR, expiração da sessão Codex e indisponibilidade das fontes.
- Revisão humana formal antes de protocolar ou publicar qualquer artefato.

## Critérios mínimos de aceitação documental

1. Arquivo abre e renderiza.
2. Não há páginas em branco inesperadas, texto cortado ou caracteres ilegíveis.
3. Todas as referências citadas existem no conjunto de evidências.
4. Campos pendentes aparecem destacados.
5. Valores, datas, partes e objeto são coerentes em todas as seções.
6. O documento registra que é minuta enquanto não aprovado.
7. A fonte do modelo e sua versão constam dos metadados.

