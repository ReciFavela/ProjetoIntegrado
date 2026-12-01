"""Reavalia SVM e Random Forest (Parte 2) com a mesma divisao por objeto da CNN.

Usa dados_processados/grupos.csv (gerado por scripts/treinar_cnn_grupos.py):
treino + validacao para ajustar (busca em grade com validacao cruzada por grupo),
teste so no final. Features iguais as da Parte 2 (HOG + LBP + histograma de cor).

Saidas:
  modelos/classicos_grupos_resultado.json
  modelos/comparacao_final.png   F1-macro dos tres modelos + F1 por classe (le cnn_grupos_resultado.json)

Uso: python scripts/avaliar_classicos_grupos.py  (na raiz do repo)
"""
import json
from pathlib import Path, PureWindowsPath

import numpy as np
import pandas as pd
from skimage.color import rgb2gray
from skimage.feature import hog, local_binary_pattern
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, classification_report
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

RAIZ = Path(__file__).resolve().parent.parent  # pasta raiz do projeto
CLASSES = ["HDPE", "PET", "PP"]  # mesma ordem das pastas do dataset (HDPE = PEAD)


def extrair_features(imagem):
    """Mesmas features da Parte 2.

    Transforma a imagem numa lista de números que descrevem:
    - HOG: formas e contornos;
    - LBP: textura da superfície;
    - histograma de cor: quanto tem de cada cor.
    """
    cinza = rgb2gray(imagem)
    feat_hog = hog(cinza, orientations=9, pixels_per_cell=(16, 16), cells_per_block=(2, 2),
                   block_norm="L2-Hys", feature_vector=True)
    lbp = local_binary_pattern(cinza, P=24, R=3, method="uniform")
    hist_lbp, _ = np.histogram(lbp, bins=np.arange(0, 27), range=(0, 26), density=True)
    hist_cor = np.concatenate([np.histogram(imagem[..., c], bins=32, range=(0, 1), density=True)[0] for c in range(3)])
    return np.concatenate([feat_hog, hist_lbp, hist_cor]).astype(np.float32)


def main():
    # Carrega as imagens já processadas e a lista de grupos (qual foto é de qual objeto).
    X = np.load(RAIZ / "dados_processados" / "X.npy", mmap_mode="r")
    inv = pd.read_csv(RAIZ / "dados_processados" / "inventario.csv")
    grupos = pd.read_csv(RAIZ / "dados_processados" / "grupos.csv")
    # Liga cada linha de grupos.csv à posição da imagem em X.npy (pelo caminho do arquivo).
    chave = lambda c: str(PureWindowsPath(c))
    pos = {chave(c): i for i, c in enumerate(inv["caminho"])}
    idx = np.array([pos[chave(c)] for c in grupos["caminho"]])

    feats = np.array([extrair_features(X[i]) for i in idx])  # features de cada foto
    y = grupos["classe"].map(CLASSES.index).values  # resposta certa (0, 1 ou 2)
    g = grupos["grupo"].values  # número do objeto
    tr = (grupos["conjunto"] != "teste").values  # treino + validação
    te = ~tr  # teste

    # Validação cruzada que nunca separa fotos do mesmo objeto.
    cv = StratifiedGroupKFold(3, shuffle=True, random_state=42)
    # Testa várias combinações de parâmetros e fica com a melhor de cada modelo.
    buscas = {
        "SVM (RBF)": GridSearchCV(
            make_pipeline(StandardScaler(), SVC(kernel="rbf", class_weight="balanced", random_state=42)),
            {"svc__C": [0.1, 1, 10, 100], "svc__gamma": ["scale", 0.01, 0.001]}, cv=cv, scoring="f1_macro", n_jobs=-1),
        "Random Forest": GridSearchCV(
            RandomForestClassifier(class_weight="balanced", random_state=42),
            {"n_estimators": [100, 300], "max_depth": [None, 10, 20], "min_samples_leaf": [1, 2, 4]},
            cv=cv, scoring="f1_macro", n_jobs=-1),
    }
    saida = {}
    for nome, busca in buscas.items():
        busca.fit(feats[tr], y[tr], groups=g[tr])  # treina
        pred = busca.predict(feats[te])  # testa com fotos que ele nunca viu
        r = classification_report(y[te], pred, target_names=CLASSES, output_dict=True)
        saida[nome] = {"params": busca.best_params_, "accuracy": accuracy_score(y[te], pred),
                       "f1_macro": f1_score(y[te], pred, average="macro"),
                       "por_classe": {c: {k: r[c][k] for k in ("precision", "recall", "f1-score", "support")} for c in CLASSES}}
        print(f"{nome}: {busca.best_params_}  acc={saida[nome]['accuracy']:.3f}  f1={saida[nome]['f1_macro']:.3f}")
        print(classification_report(y[te], pred, target_names=CLASSES, digits=2))

    # Salva os resultados e gera o gráfico de comparação.
    (RAIZ / "modelos" / "classicos_grupos_resultado.json").write_text(json.dumps(saida, indent=2), encoding="utf-8")
    grafico_comparacao(saida)


def grafico_comparacao(classicos):
    """Gera o gráfico comparando SVM, Random Forest e CNN."""
    import matplotlib
    matplotlib.use("Agg")  # salva em arquivo, sem abrir janela
    import matplotlib.pyplot as plt

    # Lê os resultados da CNN e calcula as mesmas métricas.
    cnn = json.loads((RAIZ / "modelos" / "cnn_grupos_resultado.json").read_text(encoding="utf-8"))
    yt, yp = cnn["teste"]["y_true"], cnn["teste"]["y_pred"]
    r = classification_report(yt, yp, target_names=CLASSES, output_dict=True)
    f1 = {"Random Forest": classicos["Random Forest"]["f1_macro"], "SVM (RBF)": classicos["SVM (RBF)"]["f1_macro"],
          "CNN ResNet50": f1_score(yt, yp, average="macro")}
    por_classe = {"SVM (RBF)": [classicos["SVM (RBF)"]["por_classe"][c]["f1-score"] for c in CLASSES],
                  "CNN ResNet50": [r[c]["f1-score"] for c in CLASSES]}

    plt.rcParams.update({"font.family": ["Arial", "DejaVu Sans"], "font.size": 12})
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.5), dpi=100)
    # Gráfico da esquerda: nota geral (F1) de cada modelo.
    cores = ["#8B9587", "#8B9587", "#1E6B45"]
    ax1.barh(list(f1), list(f1.values()), color=cores)
    for i, v in enumerate(f1.values()):
        ax1.text(v + 0.02, i, f"{v:.3f}", va="center", fontweight="bold")
    ax1.set_xlim(0, 1.05)
    ax1.set_title("F1-macro por modelo (divisão por objeto)")
    # Gráfico da direita: nota de cada plástico, SVM contra CNN.
    x = np.arange(len(CLASSES))
    for k, (nome, vals) in enumerate(por_classe.items()):
        ax2.bar(x + (k - 0.5) * 0.38, vals, width=0.36, color=["#8B9587", "#1E6B45"][k], label=nome)
    ax2.set_xticks(x, CLASSES)
    ax2.set_ylim(0, 1.05)
    ax2.set_title("F1 por classe: SVM vs CNN")
    ax2.legend(loc="lower right")
    # Remove as bordas de cima e da direita (visual mais limpo).
    for ax in (ax1, ax2):
        for lado in ("top", "right"):
            ax.spines[lado].set_visible(False)
    fig.tight_layout()
    fig.savefig(RAIZ / "modelos" / "comparacao_final.png")
    plt.close(fig)


if __name__ == "__main__":
    main()
