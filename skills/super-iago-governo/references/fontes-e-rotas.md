# Fontes e rotas oficiais

Verificação: 2026-09-03. Revalidar OpenAPI e termos antes de integração nova.

## Contratações e preços

### PNCP

- consultas públicas: `https://pncp.gov.br/api/consulta`
- OpenAPI de consultas: `https://pncp.gov.br/pncp-consulta/v3/api-docs`
- rotas principais:
  - `/v1/contratacoes/publicacao`
  - `/v1/contratacoes/atualizacao`
  - `/v1/contratacoes/proposta`
  - `/v1/contratos`
  - `/v1/atas`
  - `/v1/pca/`
- consultas são públicas.
- manutenção e publicação pertencem a plataformas credenciadas e exigem autenticação.

### Compras.gov.br Dados Abertos

- base: `https://dadosabertos.compras.gov.br`
- OpenAPI: `https://dadosabertos.compras.gov.br/v3/api-docs`
- módulos prioritários:
  - `/modulo-contratacoes/1_consultarContratacoes_PNCP_14133`
  - `/modulo-contratacoes/2_consultarItensContratacoes_PNCP_14133`
  - `/modulo-contratacoes/3_consultarResultadoItensContratacoes_PNCP_14133`
  - `/modulo-pesquisa-preco/1_consultarMaterial`
  - `/modulo-pesquisa-preco/3_consultarServico`
  - `/modulo-fornecedor/1_consultarFornecedor`
  - `/modulo-contratos/1_consultarContratos`
  - `/modulo-arp/1_consultarARP`
  - `/modulo-pgc/1_consultarPgcDetalhe`

Use arquivos CSV oficiais para cargas grandes. Use API para consultas pontuais.

## Integridade de empresas e execução pública

### Portal da Transparência

- base: `https://api.portaldatransparencia.gov.br/api-de-dados`
- OpenAPI: `https://api.portaldatransparencia.gov.br/v3/api-docs`
- credencial no cofre: `PORTAL_TRANSPARENCIA_KEY`
- no container: `PORTAL_TRANSPARENCIA_TOKEN` (compose copia KEY se TOKEN estiver vazio)
- header: `chave-api-dados`
- rotas prioritárias:
  - `/ceis`, `/cnep`, `/cepim`, `/acordos-leniencia`
  - `/licitacoes`, `/licitacoes/participantes`, `/licitacoes/itens-licitados`
  - `/contratos`, `/contratos/itens-contratados`
  - `/despesas/documentos`

Limite oficial informado: 90 requisições por minuto entre 06:00 e 23:59 e 300
entre 00:00 e 05:59. Para volume alto, use arquivos abertos.

### Receita Federal

- CNPJ aberto em lote: `https://www.gov.br/receitafederal/dados`
- API Conecta Gov de CNPJ: restrita a órgãos e entidades autorizados.
- empresa privada usa base aberta local ou serviço oficial contratado, sem se
  apresentar como órgão público.

## Legislação

### LexML

- catálogo oficial do Senado: `https://www12.senado.leg.br/dados-abertos/legislativo/legislacao/acervo-do-portal-lexml`
- SRU: `https://www.lexml.gov.br/busca/SRU`
- formato: XML.
- estado no VPS em 03/09/2026: o SRU respondeu com desafio JavaScript; usar
  navegador controlado até nova validação direta.
- use metadados para localizar a norma e confirme o texto integral em fonte oficial.

### Câmara dos Deputados

- base: `https://dadosabertos.camara.leg.br/api/v2`
- OpenAPI: `https://dadosabertos.camara.leg.br/api/v2/api-docs`
- rotas prioritárias:
  - `/proposicoes`
  - `/proposicoes/{id}`
  - `/proposicoes/{id}/tramitacoes`
  - `/proposicoes/{id}/votacoes`
  - `/orgaos`

### Senado Federal

- catálogo: `https://www12.senado.leg.br/dados-abertos/legislativo/legislacao`
- oferece pesquisa de normas por identificador, tipo, número e ano.
- use os webservices publicados no catálogo, preservando XML e URN.

### Planalto, AGU e TCU

- Planalto: texto normativo e histórico.
- AGU: modelos e listas de verificação da Lei 14.133/2021.
- TCU: acórdãos, súmulas, informativos, dados abertos e Manual de Licitações.
- use navegador quando não existir API documentada suficiente.

## Transferências e publicações

### Transferegov

- catálogo atual: `https://api-publica.transferegov.gestao.gov.br/`
- dados abertos: APIs REST e CSV.
- o ambiente anterior foi descontinuado em 2026-08-31. Não criar integração nova
  contra o endereço legado.

### Diário Oficial da União

- portal: `https://www.in.gov.br/`
- INLABS XML: `https://inlabs.in.gov.br/`
- use XML para coleta autorizada e o portal para verificação humana do ato publicado.

## Sistemas autenticados

- SICAF: navegador autenticado com gov.br.
- áreas de trabalho do PNCP e Compras.gov.br: perfil institucional.
- execução nesses sistemas requer usuário autorizado, escopo confirmado, MFA humano
  e aprovação específica para qualquer mutação.
