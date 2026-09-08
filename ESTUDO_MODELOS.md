# Ficha técnica dos modelos — PET / HDPE / PP

Comparativo real entre três abordagens de classificação treinadas no mesmo
lote de 544 fotos — o que cada uma calcula, por que a rede venceu, e onde
ela ainda erra.

| Amostras | Classes | Teste (20%) | Melhor F1-macro |
|---|---|---|---|
| 544 | 3 | 109 | **0.949** |

---

## 1. Os três modelos, lado a lado

Mesmas 544 fotos, mesmo split treino/teste (80/20, seed fixa) — a única
variável é como cada modelo "olha" pra imagem.

| Modelo | Onde roda | F1-macro | Como decide |
|---|---|---|---|
| Random Forest | Parte 2 | 0.663 | 300 árvores de decisão votando sobre features manuais |
| SVM (RBF) | Parte 2 | 0.709 | Fronteira curva sobre 6.206 números calculados à mão por foto |
| **CNN — ResNet50** | **Parte 3** | **0.949** | Vê a imagem crua (pixels), aprende suas próprias features |

![Comparação final entre os modelos](modelos/comparacao_final.png)

---

## 2. O caminho de uma foto até a etiqueta

```
entrada: foto 224x224, RGB
   |
   +--> SVM / Random Forest: HOG + LBP + histograma de cor -> vetor de 6.206 numeros
   |
   +--> CNN ResNet50: 50 camadas convolucionais -> 2.048 numeros aprendidos
   |
   v
saida: HDPE, PET ou PP
```

As duas primeiras abordagens (Parte 2) usam **features manuais**: alguém
decide de antemão que "borda", "textura" e "cor" são pistas relevantes, e
escreve o código que extrai exatamente isso de cada foto. A CNN (Parte 3)
não recebe essa decisão pronta — ela aprende sozinha, durante o treino,
quais padrões de pixel importam.

---

## 3. SVM e Random Forest: decidir com regras sobre números prontos

Antes de qualquer modelo clássico ver a foto, o notebook da Parte 2 calcula
três blocos de números pra cada imagem — **6.206 números por foto**:

- **HOG** (Histogram of Oriented Gradients) — mede a direção das bordas em
  blocos da imagem, capturando forma e contorno.
- **LBP** (Local Binary Pattern) — compara cada pixel com os vizinhos,
  capturando textura (liso, riscado, granulado).
- **Histograma de cor** — distribuição dos tons de vermelho/verde/azul,
  relevante porque PET costuma ser mais transparente, PP mais opaco.

**SVM (Support Vector Machine)** pega esses 6.206 números e procura a
fronteira que separa melhor as três classes no espaço de features — como
traçar linhas de corte entre grupos de pontos. Com kernel RBF, essa
fronteira pode ser curva, não só uma reta. O treino testou 12 combinações
de parâmetros (`C`, `gamma`) via busca em grade, escolhendo
`C=1, gamma=scale`.

**Random Forest** faz algo diferente: monta 100–300 árvores de decisão,
cada uma treinada numa amostra ligeiramente diferente dos dados, fazendo
perguntas do tipo "o valor da feature #482 é maior que X?". A classe final
é a mais votada entre todas as árvores.

### Desempenho por classe — SVM (RBF)

| Classe | Precisão | Recall | F1 | Fotos no teste |
|---|---|---|---|---|
| HDPE | 0.60 | 0.56 | 0.58 | 27 |
| PET | 0.84 | 0.82 | 0.83 | 39 |
| PP | 0.70 | 0.74 | 0.72 | 43 |
| **Acurácia geral** | | | **0.72** | 109 |

O SVM confunde HDPE com as outras classes quase 1 em cada 2 vezes
(recall 0.56). Faz sentido: HOG/LBP/cor descrevem textura e contorno geral,
mas HDPE, PET e PP fisicamente compartilham muita coisa — plástico opaco ou
translúcido em formatos parecidos de embalagem — e são pistas que uma regra
fixa, escrita antes de ver os dados, nem sempre capta.

---

## 4. CNN + Transfer Learning: aprender a própria pergunta

Uma **CNN** (rede neural convolucional) não recebe HOG nem LBP prontos. Ela
recebe a imagem em pixels e aplica, camada por camada, pequenos filtros que
deslizam sobre a foto. As primeiras camadas aprendem a detectar bordas
simples; as do meio combinam bordas em formas; as últimas combinam formas em
texturas e padrões específicos do objeto. Ninguém escreve essas regras — o
treino ajusta os filtros sozinho, olhando pros erros e corrigindo.

**ResNet50** é uma arquitetura específica de CNN, com 50 camadas e ~24
milhões de parâmetros, organizada em blocos com "atalhos" (residual
connections) que evitam que o sinal se perca ao passar por tantas camadas.
A versão usada aqui já vem pré-treinada na ImageNet — 1,2 milhão de fotos de
mil categorias genéricas (carros, animais, objetos do dia a dia).

> **O que é "transfer learning" aqui:** em vez de treinar as 50 camadas do
> zero — o que exigiria muito mais que 544 fotos — o notebook **congela**
> as 3 primeiras (que já sabem reconhecer bordas e texturas genéricas, útil
> pra qualquer foto) e treina de verdade só a última camada convolucional
> (`layer4`) mais uma cabeça nova de classificação
> (`Linear -> ReLU -> Dropout -> Linear`) ajustada pras 3 classes de plástico.

### Treino: perda e métricas de validação, época a época

![Histórico de treino da CNN](modelos/training_history.png)

A perda cai rápido nas primeiras 3 épocas e depois oscila baixo — sinal de
que o modelo já capturou o essencial logo no início, graças ao conhecimento
prévio da ImageNet. O melhor checkpoint (usado pra avaliação final) ficou
salvo na **época 3**, quando a acurácia de validação bateu 94,5% — as épocas
seguintes treinam mas não superam esse pico, então o notebook guarda sempre
o melhor e descarta o resto.

### Desempenho por classe — CNN ResNet50

Mesmas 109 fotos de teste da tabela do SVM, pra comparação direta.

| Classe | Precisão | Recall | F1 | Fotos no teste |
|---|---|---|---|---|
| HDPE | **0.96** | **1.00** | **0.98** | 26 |
| PET | **0.93** | **0.95** | **0.94** | 40 |
| PP | **0.95** | **0.91** | **0.93** | 43 |
| **Acurácia geral** | | | **0.94** | 109 |

A virada mais nítida é o HDPE: recall subiu de `0.56` (SVM) pra `1.00`
(CNN) — nenhuma foto de HDPE foi classificada errado. A rede aprendeu,
sozinha, sinais visuais mais confiáveis do que os três descritores manuais
escolhidos de antemão.

---

## 5. F1 por classe, os dois modelos frente a frente

| Classe | SVM (RBF) | CNN ResNet50 | Diferença |
|---|---|---|---|
| HDPE | 0.58 | 0.98 | **+0.40** |
| PET | 0.83 | 0.94 | +0.11 |
| PP | 0.72 | 0.93 | +0.21 |

Em toda classe a CNN ganha, mas o salto é desproporcional em HDPE —
justamente a classe com menos fotos de treino (136, contra 196 de PET e 212
de PP). Isso é o oposto do que normalmente se espera: menos dados deveria
prejudicar mais o modelo mais complexo (a CNN tem ~24M parâmetros; SVM só
ajusta um hiperplano). A explicação provável é o pré-treino na ImageNet — a
CNN não parte do zero pra "aprender a ver", só precisa aprender a diferença
específica entre os 3 tipos de plástico, o que exige muito menos exemplos
do que aprender visão do início.

---

## 6. Glossário

| Termo | Definição |
|---|---|
| **F1-macro** | Média do F1 (equilíbrio entre precisão e recall) calculada igual pra cada classe, sem dar peso extra pra classe com mais fotos. Se um modelo "chuta" sempre a classe mais comum, o F1-macro despenca mesmo que a acurácia pareça boa. |
| **Precisão / Recall** | Precisão: das fotos que o modelo chamou de "PET", quantas eram PET de verdade. Recall: das fotos que eram PET de verdade, quantas o modelo pegou. |
| **HOG / LBP** | Fórmulas fixas que resumem uma foto em números — HOG (direção de bordas) e LBP (textura local). Escritas por uma pessoa antes do treino, não aprendidas. |
| **CNN** | Rede neural convolucional: aplica filtros deslizantes sobre a imagem em camadas sucessivas, aprendendo suas próprias features durante o treino em vez de receber fórmulas prontas. |
| **ResNet50** | CNN de 50 camadas com conexões residuais ("atalhos" que pulam camadas), permitindo treinar redes muito profundas sem perder o sinal de gradiente. Pré-treinada na ImageNet (1,2M fotos, 1.000 categorias). |
| **Transfer learning** | Reaproveitar uma rede já treinada em outra tarefa (aqui, reconhecer objetos genéricos) e ajustar só a parte final pra uma tarefa nova e específica — exige muito menos dados e tempo do que treinar do zero. |
| **Fine-tuning** | A parte do transfer learning em que algumas camadas voltam a ser treináveis (aqui, a `layer4` da ResNet50 + a cabeça de classificação nova), em vez de usar a rede pré-treinada 100% congelada. |
| **Época (epoch)** | Uma passada completa por todas as fotos de treino. Este treino rodou 20 épocas; o melhor checkpoint foi salvo na época 3. |

---

*Recifavela × IMT — classificação de resíduos plásticos · 544 fotos · split 80/20 · seed 42*
