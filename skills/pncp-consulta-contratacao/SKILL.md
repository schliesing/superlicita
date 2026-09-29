---
name: pncp-consulta-contratacao
description: Pesquisa editais no PNCP por UASG e termo, filtra pregão eletrônico e consulta atas, arquivos, contratação, itens e propostas no Compras.gov.br.
---

# Consulta de contratação no PNCP

Use esta skill quando o usuário quiser repetir o fluxo de investigação de uma contratação pública no PNCP, com conferência complementar no Compras.gov.br. O objetivo é chegar a um edital correto e produzir uma trilha verificável de atas, arquivos, item(ns) e propostas — não apenas abrir páginas.

## Entradas

Extraia do pedido, perguntando apenas se forem indispensáveis:

- `uasg_ou_termo`: código UASG ou palavra-chave para a busca inicial. Na demonstração foi `731060`.
- `termo_de_localizacao`: texto para localizar o resultado na página, normalmente uma expressão do objeto. Na demonstração foi `SINAPI`.
- `seletor_do_edital`: número, ano, objeto ou outro critério para distinguir o edital correto quando houver vários resultados.
- `escopo`: o que consultar depois de abrir o edital. Se omitido, consulte atas/arquivos e a contratação, item 1 e propostas quando essas áreas estiverem disponíveis.
- `baixar_arquivos`: somente faça downloads quando solicitado; confirme o arquivo no destino do navegador antes de afirmar que ele foi baixado.

Não transforme os valores usados na demonstração em constantes. UASG, termo, ano, edital, item e escopo são entradas variáveis.

## Procedimento

Comece pela API oficial do PNCP. Use o navegador apenas para áreas que a API não
cobre ou quando a API falhar de forma comprovada. No VPS, siga esta ordem:

1. conector PNCP do Superlicita;
2. Playwright com Chrome para navegação roteirizada e verificável;
3. CloakBrowser quando o portal bloquear o navegador comum;
4. browser-use somente quando a página exigir decisão visual não roteirizável;
5. CORUJA/EgoLite apenas se os navegadores do VPS falharem por IP ou detecção.

Não use a skill inexistente `computer-use`. Em navegação visual, trabalhe com a
árvore de acessibilidade e o estado renderizado atual; não dependa de coordenadas,
ordem fixa de resultados ou abas memorizadas.

1. Consulte primeiro o endpoint oficial de contratações por publicação e o índice
   de busca do PNCP. Preserve o identificador PNCP e o URL canônico do resultado.
   Se o índice desconectar, use o endpoint oficial por publicação e filtre o termo
   localmente. Isso é fallback normal, não motivo para abandonar a pesquisa.
2. Quando a interface for necessária, abra o Portal Nacional de Contratações
   Públicas e acesse Editais e Avisos de Contratações. Preencha `Palavra-chave` com
   `uasg_ou_termo`. Se necessário, ajuste status e modalidade e pressione `Buscar`.
3. Aguarde a lista estabilizar. Se a lista for extensa, aumente a paginação para 100 apenas se isso ajudar a localizar o resultado.
4. Use a busca da própria página (`Cmd+F` no Safari) com `termo_de_localizacao` ou leia os objetos exibidos. Se houver mais de uma ocorrência, escolha o resultado que também satisfaz `seletor_do_edital`; nunca clique no primeiro resultado sem conferir o contexto.
5. No detalhe do edital, valide pelo menos título/número, ano, UASG, órgão, objeto, modalidade e situação. Registre o URL canônico. Se esses dados não corresponderem ao pedido, volte à lista e selecione outro resultado.
6. Consulte as áreas pedidas, preferindo controles semânticos:
   - `Atas de Registro de Preço`: abra uma ata disponível e registre número, vigência, ID PNCP e links de arquivos.
   - `Arquivos`: liste os arquivos visíveis; use `Fazer download` somente se `baixar_arquivos` estiver ativo e confirme o resultado.
   - `Contratos/Empenhos` e `Histórico`: consulte apenas quando fizerem parte do `escopo`.
7. Use `Acessar Contratação` para abrir a contratação correspondente no Compras.gov.br. Confirme UASG, número do pregão e ano antes de prosseguir.
8. Em Compras.gov.br, consulte `Downloads relacionados a compra` se esse item estiver no escopo. Na aba `Itens`, escolha o item solicitado; na ausência de indicação, use o item 1 somente como padrão explícito.
9. Abra `Mostrar detalhes do item` e, quando solicitado ou incluído no escopo, `Visualizar propostas do item`. Expanda uma proposta apenas para examiná-la e registre o estado exibido (adjudicada, desclassificada etc.), fornecedor mascarado ou omitido quando não for necessário, valores e anexos disponíveis. Não infira dados que não estejam visíveis.
10. Ao concluir, retorne uma síntese com os URLs, identificadores e evidências observadas, separando claramente: confirmado na tela, download confirmado e etapa indisponível/pendente. Se uma nova aba ficar sem título ou o carregamento não confirmar o arquivo, trate o download como não verificado.

## Regras de segurança e qualidade

- Este fluxo é de consulta pública. Não faça login, envie propostas, altere cadastros, publique mensagens ou execute outra mutação sem autorização específica.
- Nunca contorne captcha. Se surgir captcha, troque para uma fonte oficial equivalente
  ou use a ponte CORUJA/EgoLite somente conforme a política do VPS.
- Atualize a leitura após cada navegação, troca de aba ou carregamento assíncrono. Um clique registrado não prova que a página persistiu a ação.
- Preserve divergências entre PNCP e Compras.gov.br como achados, sem “corrigi-las” por inferência.
- Não inclua credenciais, cookies, tokens ou dados pessoais desnecessários no resultado. Para fornecedores, use apenas os campos necessários à finalidade solicitada.
- Se o edital, a ata ou a proposta não puder ser confirmado visualmente, pare nessa etapa e reporte o motivo junto com o último URL confirmado.
