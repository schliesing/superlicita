# Escriba como motor documental

O Escriba é serviço canônico. Super-Iago não replica renderização ou ferramentas.

## Capacidades

- listar tipos e campos de documento;
- obter molde DOCX oficial;
- analisar molde enviado;
- gerar documento;
- acompanhar job e progresso;
- baixar resultado;
- pesquisar e preparar modelos;
- executar ferramentas PDF;
- converter PDF para DOCX quando o motor expuser a ferramenta;
- converter DOCX, imagens e outros formatos para PDF;
- OCR, divisão, união, organização, compressão e demais operações do catálogo.

## Contrato de integração

- autenticação serviço a serviço dedicada;
- conta e tenant explícitos;
- `job_id` e chave de idempotência;
- arquivo enviado por streaming ou URL assinada;
- hash de entrada e saída;
- ferramenta e parâmetros registrados;
- timeout, retry e compensação definidos;
- saída mantida no armazenamento do tenant;
- uso e quota registrados na conta correta.

Não reutilize cookie do navegador nem JWT pessoal para integração interna.

## Fluxo documental

1. Super-Iago valida modo, tarefa, conta e autorização.
2. Superlicita coleta documentos e evidências.
3. Escriba recebe pedido tipado.
4. Escriba produz DOCX/PDF e retorna recibo.
5. Superlicita valida integridade, conteúdo, citações e layout.
6. Resultado fica como minuta.
7. WhatsApp recebe resumo e arquivo ou link autenticado.

## PDF para Word

Use a ferramenta declarada pelo catálogo do Escriba. Se indisponível, não invente
conversão alternativa silenciosa. Informe indisponibilidade técnica e preserve o
PDF original. O DOCX resultante deve passar por verificação de páginas, tabelas,
campos editáveis e texto extraído.
