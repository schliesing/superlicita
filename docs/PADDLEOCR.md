# Decisao tecnica: PaddleOCR no Super-Iago

Data da avaliacao: 2026-09-03
Repositorio avaliado: `PaddlePaddle/PaddleOCR`
Versao fixada no Labs: `v3.7.0`, commit `b03f46425e8ff4442b268ce449e3eef758146cd4`
Licenca: Apache-2.0

## Decisao

Adotar o PaddleOCR como motor estruturado opcional, em um container `ocr-worker` separado. Nao substituir agora o fluxo leve existente.

Ordem operacional:

1. extracao nativa de texto do PDF;
2. OCRmyPDF/Tesseract para pagina simples ou camada pesquisavel;
3. PP-OCRv6 Small local quando a pagina for imagem ou a confianca do OCR simples for baixa;
4. PP-StructureV3 somente quando houver tabela, carimbo, formula, diagrama ou layout complexo.

O worker recebe arquivo, paginas e modo. Devolve JSON normalizado com texto, Markdown, pagina, caixas, confianca, tabelas e elementos detectados. Esses metadados entram no RAG junto com a origem, sem perder a rastreabilidade do documento.

## Ganhos concretos

- Editais e atas digitalizados: reconhecimento em portugues com caixas e confianca por trecho.
- Planilhas e tabelas dentro de PDF: reconstrucao estruturada em HTML/Markdown, util para itens, quantidades, valores e lotes.
- Carimbos e selos: deteccao separada para documentos assinados ou escaneados.
- Ordem de leitura: melhora a indexacao de documentos em colunas e anexos complexos.
- PDF para Word: o Escriba pode usar os blocos estruturados para gerar DOCX mais editavel que a conversao puramente posicional.
- WhatsApp: fotos de edital, nota, termo ou tabela podem virar texto e dados consultaveis antes da resposta do Super-Iago.

## O que nao entra neste VPS

- PaddleOCR-VL nao sera instalado aqui. A imagem oficial e os pesos exigem espaco e GPU incompatíveis com a capacidade atual e com a meta de custo zero.
- A API hospedada e as skills oficiais com `PADDLEOCR_ACCESS_TOKEN` nao sao necessarias. O processamento sera local.
- PaddleOCR nao deve entrar na imagem principal da API. Dependencias e modelos ficam isolados para rollback, limite de memoria e atualizacao independente.

## Perfil inicial recomendado

- CPU x86-64, Python 3.12.
- Modelo PP-OCRv6 Small em portugues.
- Uma tarefa simultanea.
- Limites iniciais: 2 CPUs e 3 GB de RAM.
- Cache de modelos em volume dedicado.
- Entrada maxima herdada do Super-Iago; nenhum arquivo publico ou sem validacao MIME.
- Timeout, fila Celery, hash SHA-256 e telemetria sem conteudo do cliente.

PP-StructureV3 entra em perfil separado, com limite maior, somente quando o classificador de complexidade justificar. Os numeros publicados pelo projeto sao referencia do fornecedor, nao benchmark deste VPS.

## Criterios de promocao apos a quarentena

- Conjunto real e anonimizado com edital nativo, PDF escaneado, ata, tabela de itens e documento com carimbo.
- Comparacao contra Tesseract: acuracia do texto, campos de licitacao, tabela, tempo, RAM e tamanho dos artefatos.
- Nenhuma regressao no fluxo atual.
- Canario isolado e removivel.
- Revisao de seguranca da imagem e dependencias.
- So promover se melhorar campos recuperados ou qualidade do DOCX com custo aceitavel.

## Fontes oficiais

- Repositorio: https://github.com/PaddlePaddle/PaddleOCR
- PP-OCRv6: https://www.paddleocr.ai/latest/en/version3.x/algorithm/PP-OCRv6/PP-OCRv6.html
- PP-StructureV3: https://www.paddleocr.ai/latest/en/version3.x/algorithm/PP-StructureV3/PP-StructureV3.html
- Uso do PP-StructureV3: https://www.paddleocr.ai/latest/en/version3.x/pipeline_usage/PP-StructureV3.html
- Serving local: https://www.paddleocr.ai/main/en/version3.x/inference_deployment/serving/serving.html
- Inferencia CPU: https://www.paddleocr.ai/latest/en/version3.x/inference_deployment/local_inference/high_performance_inference.html
- Instalacao do PaddlePaddle: https://www.paddleocr.ai/main/en/version3.x/paddlepaddle_installation.html
