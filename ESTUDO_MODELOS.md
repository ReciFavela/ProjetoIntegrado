# Ficha técnica dos modelos — PET / HDPE / PP

Comparativo real entre três abordagens de classificação treinadas no mesmo
lote de 544 fotos — o que cada uma calcula, por que a rede venceu, e onde
ela ainda erra.

| Fotos | Objetos (estimados) | Classes | Teste | Melhor F1-macro |
|---|---|---|---|---|
| 544 | ~184 | 3 | 109 fotos, objetos fora do treino | **0.910** |

> **Divisão por objeto.** Cada objeto do dataset foi fotografado várias vezes,
> em ângulos diferentes. Os números desta ficha vêm de uma divisão em que
> todas as fotos de um mesmo objeto ficam no mesmo conjunto (treino, validação
> ou teste) — ver a seção 2. Na divisão aleatória por foto usada antes nos
> notebooks, os resultados saíam inflados (CNN 0.957, SVM 0.709, RF 0.663).

---

## 1. Os três modelos, lado a lado

Mesmas fotos, mesma divisão por objeto — a única variável é como cada modelo
"olha" pra imagem.

| Modelo | Onde roda | F1-macro | Acurácia | Como decide |
|---|---|---|---|---|
| Random Forest | Parte 2 | 0.603 | 0.62 | 300 árvores de decisão votando sobre features manuais |
| SVM (RBF) | Parte 2 | 0.651 | 0.66 | Fronteira curva sobre 6.206 números calculados à mão por foto |
| **CNN — ResNet50** | **Parte 3** | **0.910** | **0.91** | Vê a imagem crua (pixels), aprende suas próprias features |

![Comparação final entre os modelos](modelos/comparacao_final.png)

---

## 2. Por que dividir por objeto

O dataset tem várias fotos do mesmo objeto (a mesma garrafa, de frente e de
lado). Numa divisão aleatória por foto, uma foto do objeto vai pro treino e
outra pro teste — e o modelo acerta o teste porque **lembra o objeto**, não
porque reconhece o tipo de plástico. Na esteira, todo objeto é novo, então
esse acerto não se repete.

Sinal de que isso acontecia: só com features genéricas da ImageNet, sem
treino nenhum, buscar a foto mais parecida no treino já acertava a classe de
**92,7%** das fotos de teste. Vários pares eram visivelmente o mesmo objeto.

Como as fotos não têm identificação de objeto, os grupos são estimados
(`scripts/treinar_cnn_grupos.py`):

- **Semelhança visual:** embeddings da ResNet50 (ImageNet), clustering
  aglomerativo por classe (cosseno, average, limiar 0.30).
- **Numeração do arquivo:** fotos da mesma classe com número até ±2 de
  distância (`Plastic_250`, `Plastic_251`) e também parecidas (cosseno ≥ 0.75)
  entram no mesmo grupo — costumam ser o mesmo objeto fotografado em sequência.

Resultado: ~184 objetos (HDPE 42, PET 49, PP 93). Agrupar demais é seguro —
só deixa o teste mais difícil; agrupar de menos é que vazaria.

Divisão (estratificada por classe, `StratifiedGroupKFold`, seed 42):
treino 372 fotos, validação 63, teste 109. A melhor época é escolhida pela
validação; o teste só é usado no final. A divisão fica salva em
`dados_processados/grupos.csv`.

---

## 3. O caminho de uma foto até a etiqueta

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

## 4. SVM e Random Forest: decidir com regras sobre números prontos

Antes de qualquer modelo clássico ver a foto, são calculados três blocos de
números pra cada imagem — **6.206 números por foto**:

- **HOG** (Histogram of Oriented Gradients) — mede a direção das bordas em
  blocos da imagem, capturando forma e contorno.
- **LBP** (Local Binary Pattern) — compara cada pixel com os vizinhos,
  capturando textura (liso, riscado, granulado).
- **Histograma de cor** — distribuição dos tons de vermelho/verde/azul,
  relevante porque PET costuma ser mais transparente, PP mais opaco.

**SVM (Support Vector Machine)** pega esses 6.206 números e procura a
fronteira que separa melhor as três classes no espaço de features. Com kernel
RBF, essa fronteira pode ser curva. A busca em grade (12 combinações de `C` e
`gamma`, validação cruzada por grupo) escolheu `C=10, gamma=scale`.

**Random Forest** monta várias árvores de decisão, cada uma treinada numa
amostra ligeiramente diferente dos dados, fazendo perguntas do tipo "o valor
da feature #482 é maior que X?". A classe final é a mais votada. Melhor
configuração: 300 árvores, profundidade máxima 10, `min_samples_leaf=2`.

Avaliação: `scripts/avaliar_classicos_grupos.py`.

### Desempenho por classe — SVM (RBF)

| Classe | Precisão | Recall | F1 | Fotos no teste |
|---|---|---|---|---|
| HDPE | 0.62 | 0.48 | 0.54 | 27 |
| PET | 0.96 | 0.62 | 0.76 | 40 |
| PP | 0.55 | 0.81 | 0.65 | 42 |
| **Acurácia geral** | | | **0.66** | 109 |

O SVM erra mais da metade das fotos de HDPE (recall 0.48) e joga muita coisa
em PP (precisão 0.55). HOG/LBP/cor descrevem textura e contorno geral, mas
HDPE, PET e PP compartilham muita coisa — plástico opaco ou translúcido em
formatos parecidos — e uma regra fixa, escrita antes de ver os dados, nem
sempre capta a diferença. Com objetos novos no teste, essa limitação aparece
mais do que na divisão por foto.

---

## 5. CNN + Transfer Learning: aprender a própria pergunta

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
> zero — o que exigiria muito mais que 544 fotos — o modelo **congela**
> as 3 primeiras (que já sabem reconhecer bordas e texturas genéricas, útil
> pra qualquer foto) e treina de verdade só a última camada convolucional
> (`layer4`) mais uma cabeça nova de classificação
> (`Linear -> ReLU -> Dropout -> Linear`) ajustada pras 3 classes de plástico.

### Treino: acurácia de treino e de validação, época a época

![Curva de treino da CNN](relatorio/fig/real_curva.png)

A acurácia de treino passa de 90% já na época 2 e chega perto de 100%; a de
validação, medida em objetos fora do treino, oscila entre 0.81 e 0.95. A
distância entre as duas mostra que o modelo memoriza o treino com facilidade —
esperado com tão poucos objetos. O checkpoint salvo é o da **época 3**, com a
melhor validação (95,2%); as épocas seguintes não superam esse pico.

### Desempenho por classe — CNN ResNet50

Mesmas 109 fotos de teste da tabela do SVM, pra comparação direta.

| Classe | Precisão | Recall | F1 | Fotos no teste |
|---|---|---|---|---|
| HDPE | **0.93** | **0.93** | **0.93** | 27 |
| PET | **0.88** | **0.93** | **0.90** | 40 |
| PP | **0.93** | **0.88** | **0.90** | 42 |
| **Acurácia geral** | | | **0.91** | 109 |

![Matriz de confusão da CNN](relatorio/fig/real_matriz.png)

A virada mais nítida é o HDPE: recall subiu de `0.48` (SVM) pra `0.93`
(CNN). Os erros que sobram se espalham entre as três classes, e PET e PP
formam o par mais confundido (6 das 10 fotos erradas).

---

## 6. F1 por classe, os dois modelos frente a frente

| Classe | SVM (RBF) | CNN ResNet50 | Diferença |
|---|---|---|---|
| HDPE | 0.54 | 0.93 | **+0.39** |
| PET | 0.76 | 0.90 | +0.14 |
| PP | 0.65 | 0.90 | +0.25 |

Em toda classe a CNN ganha, e o salto é maior em HDPE — uma das classes com
menos variedade (42 objetos, contra 49 de PET e 93 de PP). Menos dados
deveria prejudicar mais o modelo mais complexo (a CNN tem ~24M parâmetros).
A explicação provável é o pré-treino na ImageNet: a CNN não parte do zero pra
"aprender a ver", só precisa aprender a diferença específica entre os 3 tipos
de plástico, o que exige muito menos exemplos.

### Limites deste resultado

- **Teste pequeno:** 109 fotos de 35 objetos. Uma divisão diferente pode
  mover o número alguns pontos para cima ou para baixo.
- **Grupos estimados:** a identificação de objeto é automática; algum par do
  mesmo objeto pode ter escapado.
- **Fotos públicas:** a esteira tem iluminação, movimento e sujeira
  diferentes. O número que vale para a operação vem do treino com imagens
  reais da cooperativa.

---

## 7. Glossário

| Termo | Definição |
|---|---|
| **F1-macro** | Média do F1 (equilíbrio entre precisão e recall) calculada igual pra cada classe, sem dar peso extra pra classe com mais fotos. Se um modelo "chuta" sempre a classe mais comum, o F1-macro despenca mesmo que a acurácia pareça boa. |
| **Precisão / Recall** | Precisão: das fotos que o modelo chamou de "PET", quantas eram PET de verdade. Recall: das fotos que eram PET de verdade, quantas o modelo pegou. |
| **Vazamento (data leakage)** | Quando informação do teste aparece no treino — aqui, fotos do mesmo objeto nos dois lados. O modelo parece melhor do que é em dados novos. |
| **Divisão por grupo** | Separar treino e teste por grupo (aqui, por objeto) em vez de por foto, para que nenhum grupo apareça dos dois lados. |
| **HOG / LBP** | Fórmulas fixas que resumem uma foto em números — HOG (direção de bordas) e LBP (textura local). Escritas por uma pessoa antes do treino, não aprendidas. |
| **CNN** | Rede neural convolucional: aplica filtros deslizantes sobre a imagem em camadas sucessivas, aprendendo suas próprias features durante o treino em vez de receber fórmulas prontas. |
| **ResNet50** | CNN de 50 camadas com conexões residuais ("atalhos" que pulam camadas), permitindo treinar redes muito profundas sem perder o sinal de gradiente. Pré-treinada na ImageNet (1,2M fotos, 1.000 categorias). |
| **Transfer learning** | Reaproveitar uma rede já treinada em outra tarefa (aqui, reconhecer objetos genéricos) e ajustar só a parte final pra uma tarefa nova e específica — exige muito menos dados e tempo do que treinar do zero. |
| **Fine-tuning** | A parte do transfer learning em que algumas camadas voltam a ser treináveis (aqui, a `layer4` da ResNet50 + a cabeça de classificação nova), em vez de usar a rede pré-treinada 100% congelada. |
| **Época (epoch)** | Uma passada completa por todas as fotos de treino. Este treino rodou 20 épocas; o melhor checkpoint (pela validação) foi o da época 3. |

---

*Recifavela × IMT — classificação de resíduos plásticos · 544 fotos · ~184 objetos · divisão por objeto · seed 42*
