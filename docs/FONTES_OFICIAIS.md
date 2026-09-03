# Estratégia de fontes oficiais

## Princípio

Não existe uma relação definitiva de “todas as APIs públicas do governo”. O ecossistema combina API aberta, API com token gratuito, API contratada, arquivos em lote, portais HTML, dados estruturados em documentos e sistemas autenticados.

Por isso, cada conector deve registrar:

- autoridade e domínio oficial;
- forma de acesso e autenticação;
- termos de uso e dados pessoais envolvidos;
- frequência de atualização;
- cobertura temporal e territorial;
- limite de requisições;
- formato e esquema observado;
- última verificação bem-sucedida;
- hash do conteúdo coletado;
- estratégia de contingência.

## Núcleo federal validado

| Fonte | Uso no produto | Acesso |
| --- | --- | --- |
| [PNCP](https://www.gov.br/pncp/) | PCA, contratações, editais, atas, contratos e anexos | API pública REST e arquivos |
| [Compras.gov.br - Dados Abertos](https://www.gov.br/compras/pt-br/cidadao/portal-de-dados-abertos) | SIASG, catálogo, compras, fornecedores e preços | API REST e CSV |
| [Portal da Transparência](https://portaldatransparencia.gov.br/api-de-dados) | contratos, despesas, CEIS, CNEP e CEPIM | API com token gratuito e CSV |
| [Receita Federal - Dados Abertos](https://www.gov.br/receitafederal/pt-br/acesso-a-informacao/dados-abertos) | base local de CNPJ | arquivos em lote |
| [SERPRO - Consulta CNPJ](https://www.loja.serpro.gov.br/consulta-cnpj/product/consultacnpj) | consulta oficial em tempo real | API contratada OAuth2 |
| [AGU - Modelos Lei 14.133](https://www.gov.br/agu/pt-br/composicao/cgu/cgu/modelos/licitacoesecontratos/14133) | modelos e listas de verificação | documentos versionados |
| [Portal de Compras - Legislação](https://www.gov.br/compras/pt-br/acesso-a-informacao/legislacao) | leis e regulamentação temática | portal oficial |
| [TCU - Dados Abertos](https://sites.tcu.gov.br/dados-abertos/) | jurisprudência e normativos | dados abertos e documentos |
| [Manual do TCU](https://licitacoesecontratos.tcu.gov.br/manual/) | orientação preventiva e jurisprudência organizada | portal e PDF |
| [LexML](https://www.lexml.gov.br/) | legislação, jurisprudência e URNs | pesquisa e metadados |
| [Planalto - Legislação](https://www4.planalto.gov.br/legislacao/) | texto oficial de leis e decretos federais | portal web |
| [Dados.gov.br](https://dados.gov.br/swagger-ui/index.html) | descoberta de novos conjuntos oficiais | API de catálogo |
| [CAIXA - SINAPI](https://www.caixa.gov.br/poder-publico/modernizacao-gestao/sinapi/Paginas/default.aspx) | insumos, composições e custos | XLS/PDF e cadernos |
| [IBGE - SINAPI](https://www.ibge.gov.br/estatisticas/economicas/precos-e-custos/9270-sistema-nacional-de-pesquisa-de-custos-e-indices-da-construcao-civil.html) | índices e séries mensais | portal e SIDRA |

## Restrições importantes

- SICAF contém funções autenticadas e não possui, até a verificação deste catálogo, API pública geral confirmada para automatizar tudo. Não usar scraping disfarçado.
- Certidões de FGTS, débitos trabalhistas, Receita/PGFN e cadastros correlatos possuem regras e mecanismos próprios. Uma tela pública não equivale a autorização para consulta massiva.
- O CNPJ gratuito da Receita é distribuído em lote. Consulta oficial individual em tempo real pelo SERPRO é serviço diferente e contratado.
- Jurisprudência selecionada e boletins são instrumentos de pesquisa; a decisão integral e o contexto processual devem ser recuperados antes de fundamentar uma conclusão.
- Modelos oficiais mudam. O sistema deve preservar versões antigas e destacar qual versão originou cada minuta.

