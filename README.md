# ReciFavela — Identificador de Plásticos

Programa que **olha os vídeos gravados** e conta quanto de cada plástico apareceu: **PET**, **HDPE** ou **PP**.
No final ele gera uma página (`relatorio.html`) e planilhas (`.csv`) que abrem no Excel.

Projeto Recifavela × IMT.

---

## Como usar (para quem só quer rodar)

Você precisa de **3 coisas**: o programa, os vídeos e dois minutos.

1. **Baixe o programa** na página de *Releases* do GitHub:
   - Windows: `recifavela-analisar-windows.zip`
   - Linux: `recifavela-analisar-linux.zip`

   Descompacte em qualquer pasta.

2. **Abra o terminal** (Windows: tecla Windows → digite `cmd` → Enter) dentro da pasta do programa e rode,
   trocando o caminho pela pasta onde estão as gravações:

   ```
   recifavela-analisar --pasta D:\gravacoes
   ```

   No Linux: `./recifavela-analisar --pasta /dados/gravacoes`

3. **Espere terminar** (aparece "Pronto!") e abra o arquivo `relatorio.html` dentro da pasta
   `resultados_AAAA-MM-DD` que foi criada.

Por padrão ele analisa só os vídeos dos **últimos 7 dias**, olhando 1 foto a cada 2 segundos de vídeo.

### Quer mudar algo?

| Opção | O que faz | Exemplo |
|---|---|---|
| `--dias` | Quantos dias para trás | `--dias 3` |
| `--intervalo` | Tirar 1 foto a cada N segundos (maior = mais rápido, menos preciso) | `--intervalo 5` |
| `--saida` | Onde salvar os resultados | `--saida C:\relatorios` |
| `--confianca-minima` | Abaixo disso o modelo diz "INDEFINIDO" | `--confianca-minima 0.7` |

Lista completa: `recifavela-analisar --help`

### O que sai de resultado

| Arquivo | Para quê |
|---|---|
| `relatorio.html` | Resumo bonito: total por plástico e por dia. Abre no navegador |
| `resumo_por_dia.csv` | Mesma tabela, para Excel |
| `frames.csv` | Detalhe: cada foto analisada, o vídeo, o segundo e a resposta do modelo |

### Deu problema?

| Mensagem | O que fazer |
|---|---|
| `Pasta não encontrada` | Confira o caminho. Se tiver espaço, use aspas: `--pasta "D:\minhas gravacoes"` |
| `Nenhum vídeo dos últimos 7 dias` | Os vídeos são mais antigos? Use `--dias 30` |
| `Vídeos com problema` (no relatório) | Aquele arquivo está corrompido; os outros foram analisados normalmente |

Mais detalhes para quem administra o servidor (agendar toda semana, etc.): [`docs/GUIA_SERVIDOR.md`](docs/GUIA_SERVIDOR.md).

---

## Para desenvolvedores

```
recifavela/      código do programa de análise (leia analisar.py primeiro)
tests/           testes automáticos     → python -m pytest
scripts/         treino do modelo, exportação ONNX, YOLO
packaging/       como gerar o executável
infra/           bancos de dados opcionais (MongoDB, InfluxDB, MinIO) via Docker
notebooks        parte1..3 (*.ipynb) — exploração e treino dos modelos
docs/            estudo dos modelos, relatório, pipeline completo e documentação
```

### Rodar a partir do código

```
python -m venv .venv && .venv\Scripts\activate        (Linux: source .venv/bin/activate)
pip install -r requirements-app.txt pytest onnx
python -m pytest
python -m recifavela --pasta <gravacoes>
```

### Gerar o modelo e o executável

```
pip install -r requirements.txt                 # inclui PyTorch (só para treinar/exportar)
python scripts/treinar_cnn_grupos.py            # treina (precisa da pasta dataset/)
python scripts/exportar_onnx.py                 # gera modelos/classificador.onnx
pyinstaller packaging/recifavela.spec --noconfirm   # gera dist/recifavela-analisar
```

O executável de Linux é gerado automaticamente no GitHub Actions
(`.github/workflows/build.yml`) — não dá para gerar o de Linux no Windows.

### Como funciona (resumo)

```
vídeo ──► 1 foto a cada N s ──► redimensiona 224×224 ──► ResNet50 (ONNX) ──► PET / HDPE / PP / INDEFINIDO
                                                                         └──► CSV + relatório HTML
```

- **Modelo:** ResNet50 com *transfer learning*; ~91% de acerto no teste sem vazamento
  (divisão por objeto — ver [`docs/ESTUDO_MODELOS.md`](docs/ESTUDO_MODELOS.md)). O número de 95% dos notebooks
  é inflado, pois fotos do mesmo objeto caíam no treino e no teste.
- **ONNX Runtime** em vez de PyTorch: executável de ~180 MB (com PyTorch passaria de 1 GB) e roda em CPU, sem placa de vídeo.
- Limitação conhecida: o modelo só conhece **3 classes**. Um objeto que não é plástico (ou outro tipo,
  como PS/PVC) será classificado como uma das 3 ou como INDEFINIDO.

### Documentação

- [`docs/GUIA_SERVIDOR.md`](docs/GUIA_SERVIDOR.md) — instalar e agendar no servidor
- [`docs/PIPELINE_ML.md`](docs/PIPELINE_ML.md) — pipeline de ML completo (partes 1–5, YOLO, Docker)
- [`docs/ESTUDO_MODELOS.md`](docs/ESTUDO_MODELOS.md) — comparação SVM × Random Forest × CNN
- [`docs/INTEGRACAO_GRUPO1.md`](docs/INTEGRACAO_GRUPO1.md) — o que foi aproveitado do repositório Grupo1
