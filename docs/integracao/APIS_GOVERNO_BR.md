# APIs oficiais do Governo Brasileiro para o Superlicita

Verificação: 2026-09-03

Escopo: fontes federais relevantes para licitações, legislação, integridade de
fornecedores, contratos, preços e execução pública.

## Prioridade 1

### PNCP

- uso: PCA, contratações, propostas, atas, contratos e documentos.
- consulta pública: `https://pncp.gov.br/api/consulta`
- OpenAPI: `https://pncp.gov.br/pncp-consulta/v3/api-docs`
- integração de manutenção: `https://pncp.gov.br/api/pncp`
- regra: consulta é pública. Inclusão, alteração e exclusão exigem plataforma
  credenciada e autorização.

Rotas de consulta confirmadas:

- `/v1/contratacoes/publicacao`
- `/v1/contratacoes/atualizacao`
- `/v1/contratacoes/proposta`
- `/v1/contratos`
- `/v1/contratos/atualizacao`
- `/v1/atas`
- `/v1/atas/atualizacao`
- `/v1/pca/`

### Compras.gov.br Dados Abertos

- base: `https://dadosabertos.compras.gov.br`
- OpenAPI: `https://dadosabertos.compras.gov.br/v3/api-docs`
- uso: CATMAT, CATSER, fornecedores, preços praticados, contratações, resultados,
  contratos, atas, planejamento e legado.

Módulos confirmados:

- `modulo-contratacoes`
- `modulo-pesquisa-preco`
- `modulo-fornecedor`
- `modulo-contratos`
- `modulo-arp`
- `modulo-pgc`
- `modulo-material`
- `modulo-servico`
- `modulo-uasg`
- `modulo-legado`

### Portal da Transparência

- base: `https://api.portaldatransparencia.gov.br/api-de-dados`
- OpenAPI: `https://api.portaldatransparencia.gov.br/v3/api-docs`
- autenticação: token gratuito no header `chave-api-dados`.
- uso: CEIS, CNEP, CEPIM, acordos de leniência, licitações, participantes, itens,
  contratos, despesas, convênios e órgãos SIAFI.
- limite informado pelo portal: 90 requisições por minuto de 06:00 a 23:59 e 300
  de 00:00 a 05:59.

### Receita Federal e Conecta Gov

- CNPJ aberto: arquivos oficiais em lote para base local.
- Consulta CNPJ Conecta Gov: APIs Básica, QSA e Empresa, restritas a órgãos e
  entidades autorizados.
- regra: modo empresa não pode usar credencial ou escopo exclusivo de órgão público.

## Legislação

### LexML

- webservice SRU: `https://www.lexml.gov.br/busca/SRU`
- formato: XML.
- uso: localizar normas, proposições, jurisprudência, doutrina e URN.
- estado no VPS em 03/09/2026: a chamada direta recebeu desafio JavaScript;
  usar navegador controlado até uma nova validação direta.
- validação: recuperar o texto integral na fonte oficial antes de fundamentar
  documento.

### Câmara dos Deputados

- base: `https://dadosabertos.camara.leg.br/api/v2`
- OpenAPI: `https://dadosabertos.camara.leg.br/api/v2/api-docs`
- uso: proposições, autores, tramitações, votações, órgãos e eventos.

### Senado Federal

- catálogo: `https://www12.senado.leg.br/dados-abertos/legislativo/legislacao`
- uso: pesquisa e detalhamento de normas por identificador, tipo, número, ano e URN.

### Planalto, AGU e TCU

Não foi confirmada API geral suficiente para todo o fluxo necessário. Usar portal
oficial, documentos versionados e navegador controlado.

- Planalto: Constituição, leis, decretos e histórico normativo.
- AGU/MGI: modelos e listas de verificação da Lei 14.133/2021.
- TCU: acórdãos, súmulas, informativos, dados abertos e manual.

## Execução e transferências

### Transferegov

- catálogo atual: `https://api-publica.transferegov.gestao.gov.br/`
- uso: transferências especiais, emendas, pagamentos, execução e TED.
- migração: o ambiente anterior foi descontinuado em 31/08/2026.

### Diário Oficial da União

- INLABS: XML diário para processamento autorizado.
- portal `in.gov.br`: verificação humana e fonte publicada.

## Navegador obrigatório

Casos prioritários:

- SICAF autenticado;
- áreas de trabalho do Compras.gov.br;
- modelos AGU sem endpoint estável;
- pesquisa TCU quando dados abertos não cobrem o documento;
- Planalto;
- portais estaduais e municipais sem API documentada.

Ordem: Agent Browser, Agent Reach para leitura sem interação, Playwright e
Playwright com CloakBrowser. CAPTCHA, MFA, assinatura, envio, homologação e protocolo
exigem intervenção ou aprovação humana.

## Decisão de produto

- API primeiro.
- arquivos abertos para cargas grandes.
- navegador para lacunas.
- fonte e versão preservadas.
- conectores de escrita separados dos conectores de consulta.
- credenciais e permissões distintas entre `empresa` e `orgao_publico`.
