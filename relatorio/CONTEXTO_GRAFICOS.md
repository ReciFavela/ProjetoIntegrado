# Contexto: gráficos do Relatório Geral ReciFavela

Este arquivo passa o contexto de uma conversa anterior para continuar o trabalho no repositório do projeto. O objetivo é **gerar os gráficos com dados reais** e colocá-los no relatório.

## O projeto

ReciFavela é um projeto de extensão do Instituto Mauá de Tecnologia (Engenharia da Computação) com a Cooperativa ReciFavela (Vila Prudente, SP). A ideia é usar as câmeras que já ficam sobre a esteira de triagem para classificar plásticos (PET, HDPE, PP) e registrar os eventos, gerando métricas de produtividade.

O que já existe no repositório (github.com/ReciFavela):
- Preparo das imagens: resize para 224x224, divisão por 255, `X.npy` com shape (921, 224, 224, 3) float32, `y.npy` com os rótulos e `inventario.csv`.
- MongoDB: um documento por imagem (arquivo, classe, rótulo, shape, tamanho, data), com upsert pelo nome do arquivo.
- InfluxDB: contagem de itens por classe ao longo do tempo.
- Worker em Python que grava nos dois bancos, tudo rodando com Docker Compose.
- Um primeiro treinamento completo do modelo, feito com imagens públicas (RealWaste).

Previsto, mas ainda não feito: imagens reais da esteira, integração com as câmeras, dashboard em Grafana e consultas em FastAPI.

## O relatório

O relatório é gerado em .docx pelo `build_relatorio.js` (docx-js), que está nesta pasta. Ele serve para validar as horas de extensão e para a cooperativa aprovar o projeto com o orçamento.

```
npm install docx sharp
node charts.js           # regenera as figuras fixas e os rascunhos em fig/
node build_relatorio.js  # gera Relatorio_Geral_ReciFavela.docx
```

Dentro do `build_relatorio.js`:
- `fig(caminho, largura, altura, legenda)` insere uma figura em largura total, com legenda numerada.
- `spec(caminho, titulo, linhas)` insere um rascunho cinza com a ficha do gráfico ao lado.
- Os textos `[preencher ...]`, `[valor]` e `[h]` aparecem destacados em amarelo para preencher à mão.

## O que fazer

Gerar cada gráfico abaixo com dados reais em `fig/real_<nome>.png`. Para colocar no relatório, trocar a chamada `...spec("fig/sk_<nome>.png", ...)` correspondente por `...fig("fig/real_<nome>.png", 600, 396, "<legenda>")`. Se um gráfico ainda não tiver dados, deixar o rascunho como está.

### Gráficos possíveis agora

| # | Arquivo do rascunho | Gráfico | Fonte dos dados |
|---|---|---|---|
| 1 | `sk_classes` | Distribuição das imagens por classe (barras verticais: classe no x, número de imagens no y) | `inventario.csv`, `y.npy` ou contagem por classe no MongoDB |
| 2 | `sk_curva` | Curva de treinamento (linhas: acurácia de treino contínua e de validação tracejada, por época) | histórico do treino em PyTorch; procurar logs ou checkpoints no repo. Se não existir, salvar o histórico no próximo treino |
| 3 | `sk_matriz` | Matriz de confusão (classe real nas linhas, prevista nas colunas, mapa de calor) | previsões do modelo no conjunto de teste, com `sklearn.metrics.confusion_matrix` |
| 4 | `sk_f1` | Precisão, recall e F1-score por classe (barras agrupadas, valores de 0 a 1) | `sklearn.metrics.classification_report` no conjunto de teste |

Depois dos gráficos 3 e 4, preencher a linha "Primeiro modelo treinado" da tabela da seção 6 com a acurácia e o F1-score.

### Só depois da integração com as câmeras (deixar o rascunho)

| # | Arquivo do rascunho | Gráfico | Fonte dos dados |
|---|---|---|---|
| 5 | `sk_hora` | Itens processados por hora (linha) | InfluxDB, contagem somada por hora |
| 6 | `sk_turno` | Composição do material por turno (barras empilhadas, uma cor por tipo) | InfluxDB, contagem por turno e por classe |

### Depois de preencher as tabelas do relatório

| # | Arquivo do rascunho | Gráfico | Fonte dos dados |
|---|---|---|---|
| 7 | `sk_orc` | Orçamento por finalidade (barras horizontais, da maior para a menor) | tabela da seção 9 |
| 8 | `sk_horas` | Horas por atividade (barras horizontais, da maior para a menor) | tabela da seção 11, a partir da planilha de horas |

## Padrão visual (manter igual às figuras atuais)

- PNG de 1500 x 990 px, fundo branco, fonte DejaVu Sans ou similar sem serifa.
- Cores das séries: verde `#2A8C5C`, laranja `#D98A00` e, se precisar de uma terceira, verde escuro `#1B4332`. Use sempre a mesma ordem e a mesma cor para cada classe em todos os gráficos.
- Mapa de calor: escala de um único verde, do claro (`#EAF4ED`) ao escuro (`#1B4332`).
- Texto em `#1F2A24` e texto secundário em `#5C6B63`. Grade clara (`#E3E8E4`), sem moldura nem caixa em volta do gráfico.
- Rótulos de valor só nas barras, sem número em cada ponto da linha. Legenda sempre que houver duas séries ou mais.
- Um único eixo y por gráfico.

## Ainda falta preencher no relatório

Coordenação, número de estudantes, período, os valores do orçamento (os itens de orçamento são sugestões e devem ser revisados), as horas por atividade e a data da apresentação final. A visita foi em 06/10 e há outra prevista para o início de dezembro.
