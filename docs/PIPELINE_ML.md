# Classificacao de Residuos Plasticos — Recifavela x IMT

Projeto de visao computacional para classificacao de tipos de plastico (PET, HDPE/PEAD, PP) a partir de imagens, aplicado ao contexto de triagem de residuos solidos.

---

## Visao geral das partes

| Parte | Arquivo | O que faz |
|---|---|---|
| 1 | `parte1_exploracao_preprocessamento.ipynb` | Le `dataset/{PET,HDPE,PP}/`, redimensiona (224x224) e normaliza as imagens. Gera `dados_processados/{X.npy,y.npy,inventario.csv}` |
| 2 | `parte2_treinamento_modelos_classicos.ipynb` | Extrai features manuais (HOG, LBP, histograma de cor) e treina SVM vs Random Forest |
| 3 | `parte3_cnn_transfer_learning.ipynb` | Fine-tuning de ResNet50 (transfer learning) direto nas imagens — melhor resultado do projeto |
| 3b | `scripts/treinar_cnn_grupos.py`, `scripts/avaliar_classicos_grupos.py` | Mesmos modelos com divisao por objeto (sem vazamento) — resultados validos |
| 4 | `yolo/` (scripts, sem notebook) | Deteccao com bounding box via YOLOv8 (localiza o objeto no frame, nao so classifica) |
| 5 | `worker/` + `docker-compose.yml` | Ingestao das imagens processadas em MongoDB + InfluxDB |

Partes 1 -> 2 e 1 -> 3 sao sequenciais (2 e 3 dependem dos dados da Parte 1). Parte 4
usa o `dataset/` direto, nao depende de 1/2/3. Parte 5 e infraestrutura, independente.

---

## Sobre os dados neste repositorio

As pastas `dataset/`, `dados_processados/`, `modelos/` e `yolo/dataset/{images,labels}/{train,val}`
sao ignoradas pelo git (so os `.gitkeep` sao versionados). Ao clonar o repositorio essas pastas
chegam vazias — veja o pre-requisito de cada parte abaixo antes de rodar.

A Parte 4 (YOLOv8) nao treina de verdade ainda: `yolo/dataset/labels/` esta vazio, falta
anotacao de bounding box. O script existe e roda, mas falha com `Dataset images not found`
ate alguem anotar imagens. Isso e esperado, nao e bug.

---

## Como os dados fluem pelo sistema

### O que acontece com a imagem

Uma foto tirada da esteira nao entra direto no modelo. Cameras tem resolucoes diferentes, e redes neurais precisam que todas as imagens tenham exatamente o mesmo tamanho.

O que o worker faz com cada imagem:

1. Abre o arquivo com PIL
2. Redimensiona para **224×224 pixels** — tamanho padrao que a maioria das redes (ResNet, EfficientNet) espera
3. Divide os valores de cor por 255, jogando tudo para a faixa **0.0 a 1.0**
4. Salva como array NumPy com shape `(224, 224, 3)` — altura, largura, canais RGB

Arquivo original: 480×640 px, RGB 0-255. Depois do processamento: 224×224 px, float32 0.0-1.0.

O `X.npy` e simplesmente 921 desses arrays empilhados: shape `(921, 224, 224, 3)`.

---

### Para que serve o MongoDB aqui

MongoDB guarda um documento por imagem processada — basicamente uma ficha de cada arquivo:

```json
{
	"arquivo": "Plastic_42.jpg",
	"classe": "Plastic",
	"label": 0,
	"shape": [224, 224, 3],
	"tamanho_bytes": 34821,
	"processado_em": "2025-05-17T10:32:14Z"
}
```

Com isso da pra saber quais imagens ja foram processadas, de qual classe, quando. Se o worker rodar duas vezes, ele nao duplica — usa upsert pelo nome do arquivo.

Quando o dataset crescer para PET / HDPE / PP separados, da pra checar rapidinho se alguma classe ficou de fora.

---

### Para que serve o InfluxDB aqui

InfluxDB e feito pra series temporais — perguntas do tipo "quantos X por hora". Cada imagem processada vira um ponto no tempo:

```
measurement:  classificacoes
tag:          classe = "Plastic"
field:        contagem = 1
timestamp:    2025-05-17T10:32:14Z
```

Hoje com o dataset estatico isso parece pouco util, mas quando a camera entrar vai ser o principal dashboard da esteira: quantas pecas passaram por minuto, se teve queda de processamento, qual classe esta dominando.

---

### Fluxo completo

```
dataset/Plastic/Plastic_1.jpg
        |
        v
   worker.py
   (abre, redimensiona 224x224, divide por 255)
        |
        |---> MongoDB: salva metadados do arquivo
        |
        '---> InfluxDB: registra contagem no tempo
```

---

## Estrutura do repositorio

```text
recifavela-plasticos/
├── parte1_exploracao_preprocessamento.ipynb   <- Notebook de vetorizacao
├── parte2_treinamento_modelos_classicos.ipynb <- Notebook de features + SVM/RF
├── parte3_cnn_transfer_learning.ipynb         <- Notebook de CNN (ResNet50 fine-tuning)
├── worker/                                    <- Worker de ingestao
│   ├── worker.py
│   ├── Dockerfile
│   └── requirements.txt
├── docker-compose.yml                         <- Sobe MongoDB + InfluxDB + worker
├── dados_processados/                         <- Vetores gerados (.npy) — vazio no clone
│   ├── X.npy
│   ├── y.npy
│   └── inventario.csv
├── dataset/                                   <- Imagens por classe — vazio no clone
│   ├── PET/
│   ├── HDPE/
│   └── PP/
├── modelos/                                   <- Modelos treinados — vazio no clone
│   ├── classificador_classico.pkl
│   ├── cnn_plastic.pth                         <- CNN da Parte 3 (divisao por foto)
│   ├── cnn_plastic_grupos.pth                  <- CNN da Parte 3b (divisao por objeto)
│   ├── cnn_config.json
│   ├── cnn_grupos_resultado.json
│   ├── classicos_grupos_resultado.json
│   ├── comparacao_final.png
│   └── training_history.png
├── yolo/                                      <- Deteccao YOLOv8, ver Parte 4
│   ├── data.yaml
│   ├── README.md
│   └── dataset/images|labels/train|val/       <- vazio no clone, gerado pelo passo 1 da Parte 4
├── scripts/
│   ├── treinar_cnn_grupos.py                   <- Parte 3b: grupos por objeto + treino da CNN
│   ├── avaliar_classicos_grupos.py             <- Parte 3b: SVM e RF no mesmo split
│   ├── yolo_prepare_dataset.py                 <- Gera yolo/dataset/ a partir de dataset/
│   ├── yolo_train.py
│   └── yolo_infer.py
└── requirements.txt                           <- Dependencias (notebooks + YOLO)
```

---

## Parte 1 — Exploracao e Vetorizacao (Notebook)

### Instalacao

```bash
pip install -r requirements.txt
```

### Como rodar

Coloque as imagens dentro de `dataset/`, organizadas em subpastas por classe:

```
dataset/
  PET/
    imagem1.jpg
    imagem2.jpg
  HDPE/
    ...
```

O codigo detecta as subpastas automaticamente e usa o nome da pasta como classe.

Abra e execute o notebook:

```bash
jupyter notebook parte1_exploracao_preprocessamento.ipynb
```

Ao final, a pasta `dados_processados/` vai conter:

- `X.npy` — todas as imagens vetorizadas (224×224, RGB, valores entre 0 e 1)
- `y.npy` — os labels numericos correspondentes
- `inventario.csv` — tabela com caminho, classe e label de cada imagem

---

## Parte 2 — Treinamento de Modelos Classicos (Notebook)

Treina e compara dois modelos de ML classico em cima das imagens ja vetorizadas
(`dados_processados/X.npy`): **SVM (RBF)** e **Random Forest**, sobre features
manuais extraidas de cada imagem (HOG, LBP, histograma de cor).

### Pre-requisito

Ter rodado a **Parte 1** antes — precisa de `dados_processados/X.npy`, `y.npy` e
`inventario.csv` existindo.

### Instalacao

```bash
pip install -r requirements.txt
```

### Como rodar

```bash
jupyter notebook parte2_treinamento_modelos_classicos.ipynb
```

ou headless:

```bash
jupyter nbconvert --to notebook --execute --inplace parte2_treinamento_modelos_classicos.ipynb
```

Ao final:

- Imprime metricas (acuracia, F1-macro, classification report) e matriz de confusao dos dois modelos
- Salva o melhor em `modelos/classificador_classico.pkl`

> **Nota:** o dataset ja tem subpastas `PET/`, `HDPE/`, `PP/` (imagens que estavam
> em `dataset/Plastic/` foram reclassificadas). Com >=2 classes o SVM treina de
> verdade (nao cai mais no `DummyClassifier` placeholder).

---

## Parte 3 — CNN / Transfer Learning (Notebook)

Complementa a Parte 2: fine-tuning de uma ResNet50 pre-treinada (ImageNet) nas
imagens de `dataset/{HDPE,PET,PP}/` diretamente (nao depende de `dados_processados/`).
Congela as 3 primeiras camadas da rede, treina `layer4` + head customizado (3 classes).

### Pre-requisito

Dataset com subpastas `HDPE/`, `PET/`, `PP/` populadas em `dataset/`.

### Como rodar

```bash
jupyter notebook parte3_cnn_transfer_learning.ipynb
```

ou headless:

```bash
jupyter nbconvert --to notebook --execute --inplace parte3_cnn_transfer_learning.ipynb
```

Ao final:

- Imprime metricas (acuracia, F1-macro, classification report) e matriz de confusao
- Salva `modelos/cnn_plastic.pth`, `modelos/cnn_config.json` e `modelos/training_history.png`

> **Atencao — vazamento na divisao aleatoria.** O notebook divide treino/teste
> por foto, mas o dataset tem varias fotos do mesmo objeto. Fotos do mesmo
> objeto caem nos dois lados e a acuracia sai inflada (0.954). O mesmo vale para
> a Parte 2. Os resultados validos sao os da divisao por objeto, abaixo.

---

## Parte 3b — Divisao por objeto (sem vazamento)

Agrupa as fotos por objeto (semelhanca visual + numeracao sequencial do arquivo),
divide treino / validacao / teste por grupo e treina a mesma ResNet50 da Parte 3.
A melhor epoca e escolhida pela validacao; o teste so e usado no final.

```bash
python scripts/treinar_cnn_grupos.py        # CNN: grupos + treino + avaliacao
python scripts/avaliar_classicos_grupos.py  # SVM e RF no mesmo split (depois do anterior)
```

Saidas:

- `dados_processados/grupos.csv` — caminho, classe, grupo (objeto) e conjunto de cada foto
- `modelos/cnn_plastic_grupos.pth` — melhor checkpoint da CNN
- `modelos/cnn_grupos_resultado.json` — historico por epoca + previsoes no teste
- `modelos/classicos_grupos_resultado.json` — metricas do SVM e do RF
- `modelos/comparacao_final.png` — comparativo dos tres modelos

---

## Parte 4 — Deteccao com YOLOv8

Pipeline de deteccao com bounding box — diferente das Partes 1, 2 e 3, que classificam
a imagem inteira, aqui o modelo localiza o objeto no frame (util pra camera da esteira).

O dataset atual so tem rotulo por imagem inteira, sem anotacao manual de caixa. Por
isso `scripts/yolo_prepare_dataset.py` gera automaticamente uma caixa cobrindo quase
o frame todo pra cada imagem (rotulo fraco) — o suficiente pra rodar o pipeline
completo de verdade agora, com pesos treinados de verdade. Nao serve pra localizar
o objeto dentro do frame ainda; pra isso, troque os `.txt` gerados por anotacao manual
real (Roboflow/LabelImg/CVAT) — o resto do pipeline nao muda.

### Instalacao

```bash
pip install -r requirements.txt
```

### 1. Preparar o dataset

```bash
python scripts/yolo_prepare_dataset.py
```

Le `dataset/` + `dados_processados/inventario.csv`, copia as imagens e gera os
rotulos (caixa de quadro-inteiro) em `yolo/dataset/images|labels/train|val/`, e
atualiza `yolo/data.yaml` com as classes encontradas. Reexecute sempre que
`dataset/` mudar.

### 2. Treinar

```bash
python scripts/yolo_train.py
```

Pesos e metricas vao para `yolo/runs/deteccao_plastico/weights/best.pt`. Roda em
CPU (mais lento) ou GPU se disponivel; `scripts/yolo_train.py` tem os hiperparametros
(epochs, imgsz, batch) pra ajustar.

### 3. Inferencia (imagem, video ou webcam)

```bash
python scripts/yolo_infer.py --source caminho/imagem.jpg
python scripts/yolo_infer.py --source caminho/video.mp4
python scripts/yolo_infer.py --source 0                    # webcam, indice 0 = primeira camera do sistema
```

`--source` aceita: caminho de arquivo (imagem/video) ou indice de webcam (`0`, `1`, ...
o Windows/OpenCV numera as cameras conectadas, `0` normalmente e a padrao/embutida).
Usa `yolo/runs/deteccao_plastico/weights/best.pt` por padrao (gerado no passo 2);
para usar outro, `--pesos caminho/para/best.pt`.

### Anotacao manual (opcional, pra deteccao localizada de verdade)

O rotulo automatico do passo 1 so diz "objeto = frame inteiro". Pra localizar o
objeto de verdade dentro do frame, anote bounding boxes com
[Roboflow](https://roboflow.com), [LabelImg](https://github.com/HumanSignal/labelImg)
ou [CVAT](https://www.cvat.ai), exportando formato YOLO: um `.txt` por imagem, uma
linha por objeto, `<classe_id> <x_centro> <y_centro> <largura> <altura>` normalizado
0-1. Substitua os `.txt` gerados em `yolo/dataset/labels/train|val/` pelos seus —
o resto do pipeline (passos 2 e 3) nao muda.

---

## Parte 5 — Ingestao com Docker

Aqui e onde o projeto comeca a ganhar forma de sistema real. Em vez de so processar imagens localmente, vamos gravar os dados em dois bancos:

- **MongoDB** guarda os metadados de cada imagem processada: nome do arquivo, classe, tamanho, forma do array. E util para consultas, filtros e rastreabilidade.
- **InfluxDB** guarda uma serie temporal de contagens por classe. Cada imagem processada gera um ponto no tempo. Isso permite ver, por exemplo, quantas garrafas PET passaram pela esteira nas ultimas 2 horas.

O **worker** e o processo Python que le as imagens, processa e grava nos dois bancos. Futuramente ele vai ler direto de uma camera ao inves de arquivos.

### Pre-requisitos

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) instalado e rodando

Sem mais nada — Python, MongoDB e InfluxDB sao gerenciados pelos containers.

### Subindo os servicos

```bash
docker compose up --build
```

Na primeira vez o Docker vai baixar as imagens do MongoDB e InfluxDB (pode demorar alguns minutos dependendo da internet). Nas proximas vezes ja esta em cache.

Voce vai ver os tres containers subindo:

```
recifavela-mongodb-1    | {"t":...} ready for connections
recifavela-influxdb-1   | ts=... level=info msg="Listening" ...
recifavela-worker-1     | 10:32:01 [INFO] MongoDB pronto
recifavela-worker-1     | 10:32:01 [INFO] InfluxDB pronto — bucket: plasticos
recifavela-worker-1     | 10:32:01 [INFO] 921 imagens encontradas
recifavela-worker-1     | Ingerindo: 100%|████████| 921/921 [01:32<00:00, ...]
recifavela-worker-1     | 10:33:33 [INFO] Pronto — 921 frames | MongoDB: 921 | InfluxDB: 921
```

### Verificando os dados

**MongoDB** — via terminal:

```bash
docker exec -it recifavela-mongodb-1 mongosh recifavela
```

```js
db.imagens.countDocuments();
// 921

db.imagens.findOne();
// {
//   _id: ObjectId(...),
//   arquivo: 'Plastic_1.jpg',
//   classe: 'Plastic',
//   label: 0,
//   shape: [224, 224, 3],
//   tamanho_bytes: 34821,
//   processado_em: ISODate(...)
// }

db.imagens.countDocuments({ classe: 'PET' });
// contagem por classe
```

**InfluxDB** — abra no navegador:

```
http://localhost:8086
```

Login: `admin` / `admin123`

Va em **Data Explorer**, selecione o bucket `plasticos` e filtre pelo measurement `classificacoes`. Voce vai ver os pontos de contagem por classe ao longo do tempo.

### Rodando so os bancos (sem o worker)

Util para inspecionar dados ou rodar o worker manualmente:

```bash
docker compose up mongodb influxdb
```

Em outro terminal:

```bash
cd worker
pip install -r requirements.txt

MONGO_URI=mongodb://localhost:27017 \
INFLUX_URL=http://localhost:8086 \
INFLUX_TOKEN=recifavela-token-dev \
INFLUX_ORG=recifavela \
INFLUX_BUCKET=plasticos \
DATASET_PATH=../dataset \
python worker.py
```

### Configuracoes do worker

As variaveis abaixo ficam no `docker-compose.yml`, secao `worker > environment`:

| Variavel        | Padrao         | Descricao                                                       |
| --------------- | -------------- | --------------------------------------------------------------- |
| `SOURCE_MODE`   | `batch`        | `batch` = le arquivos do dataset, `camera` = captura ao vivo    |
| `DATASET_PATH`  | `/app/dataset` | Caminho do dataset dentro do container                          |
| `FRAME_DELAY`   | `0.1`          | Segundos de espera entre imagens (simula velocidade da esteira) |
| `CAMERA_DEVICE` | `0`            | Indice da webcam ou URL RTSP (so no modo `camera`)              |
| `CAMERA_CLASS`  | `Plastico`     | Classe atribuida aos frames da camera                           |

### Modo camera (quando a camera chegar)

Quando tiver camera disponivel, so mude duas linhas no `docker-compose.yml`:

```yaml
SOURCE_MODE: camera
CAMERA_DEVICE: '0' # webcam USB, ou rtsp://usuario:senha@ip/stream
CAMERA_CLASS: Plastico
```

E descomente as linhas de `devices` para passar a câmera para dentro do container:

```yaml
devices:
  - /dev/video0:/dev/video0
```

### Encerrando tudo

```bash
docker compose down
```

Para apagar os dados tambem (banco zerado):

```bash
docker compose down -v
```

---

## Resultados Finais — Comparativo entre Modelos

Tres abordagens treinadas no mesmo lote de 544 fotos (PET/HDPE/PP, ~184
objetos), com divisao por objeto (Parte 3b): 109 fotos de teste, de 35 objetos
que nao aparecem no treino.

| Modelo | Onde | F1-macro | Acuracia |
|---|---|---|---|
| Random Forest | Parte 2 / 3b | 0.603 | 0.62 |
| SVM (RBF) | Parte 2 / 3b | 0.651 | 0.66 |
| **CNN — ResNet50** | **Parte 3 / 3b** | **0.910** | **0.91** |

Na divisao aleatoria por foto dos notebooks, os mesmos modelos davam 0.663,
0.709 e 0.957 — inflados pelo vazamento entre fotos do mesmo objeto.

![Comparacao final entre os modelos](modelos/comparacao_final.png)

A CNN (transfer learning com ResNet50 pre-treinada na ImageNet) supera os
modelos classicos em toda classe, com o maior ganho em HDPE (F1 de 0.54 para
0.93), uma das classes com menos variedade (42 objetos) — o pre-treino
compensa a escassez de exemplos.

Analise completa (o que e SVM/RF/CNN/ResNet50, como cada um funciona, por
que a CNN venceu, glossario de termos): ver **[`ESTUDO_MODELOS.md`](ESTUDO_MODELOS.md)**.

---

_Projeto desenvolvido em parceria entre Recifavela e IMT._
