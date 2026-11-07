"""Gera os graficos de resultado do relatorio (fig/real_*.png) com dados reais do projeto.

Fontes (geradas por scripts/treinar_cnn_grupos.py, divisao por objeto):
  2. ../modelos/cnn_grupos_resultado.json      historico por epoca
  3/4. ../modelos/cnn_grupos_resultado.json    previsoes em objetos fora do treino
  8. horas.json                                sessoes registradas + totais declarados (gera horas_totais.json)

Uso: python gerar_graficos_modelo.py  (rodar dentro de relatorio/)
"""
import json
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FuncFormatter
from sklearn.metrics import confusion_matrix, classification_report

RAIZ = Path(__file__).resolve().parent.parent
FIG = Path(__file__).resolve().parent / "fig"
CLASSES = ["HDPE", "PET", "PP"]

INK, MUTED, GRID = "#1F2A24", "#5C6B63", "#E3E8E4"
A, B, D, TINT = "#2A8C5C", "#D98A00", "#1B4332", "#EAF4ED"

plt.rcParams.update({
    "font.family": ["Arial", "DejaVu Sans"], "font.size": 15,
    "text.color": INK, "axes.labelcolor": INK, "axes.edgecolor": GRID,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.titlecolor": INK,
    "figure.facecolor": "white", "axes.facecolor": "white",
})


def br(v, casas=2):
    return f"{v:.{casas}f}".replace(".", ",")


def novo_eixo():
    fig, ax = plt.subplots(figsize=(10, 6.6), dpi=150)  # 1500 x 990 px
    for lado in ("top", "right", "left"):
        ax.spines[lado].set_visible(False)
    ax.spines["bottom"].set_color("#9AA59F")
    ax.tick_params(length=0)
    ax.grid(axis="y", color=GRID, linewidth=1.2)
    ax.set_axisbelow(True)
    return fig, ax


def salvar(fig, nome, ajustar=True):
    if ajustar:
        fig.tight_layout()
    fig.savefig(FIG / f"real_{nome}.png", dpi=150, facecolor="white")
    plt.close(fig)


def barras_agrupadas(ax, series, fmt):
    x = np.arange(len(CLASSES))
    w = 0.8 / len(series)
    for k, (nome, vals, cor) in enumerate(series):
        barras = ax.bar(x + (k - (len(series) - 1) / 2) * w, vals, width=w * 0.92, color=cor, label=nome)
        for b, v in zip(barras, vals):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height(), fmt(v),
                    ha="center", va="bottom", fontsize=13)
    ax.set_xticks(x, CLASSES)
    ax.tick_params(axis="x", labelsize=17, labelcolor=INK)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.1), ncol=len(series), frameon=False, fontsize=14)


def grafico_curva(res):
    h = res["historico"]
    ep = np.arange(1, len(h["train_acc"]) + 1)
    fig, ax = novo_eixo()
    ax.plot(ep, h["train_acc"], color=A, linewidth=3, label="Treino")
    ax.plot(ep, h["val_acc"], color=B, linewidth=3, linestyle="--", label="Validação")
    melhor = res["melhor_epoca"]
    ax.axvline(melhor, color=MUTED, linestyle=":", linewidth=1.5)
    ax.text(melhor + 0.3, 0.52, f"modelo escolhido\n(época {melhor})", color=MUTED, fontsize=13, va="bottom")
    ax.set_xlabel("Época")
    ax.set_ylabel("Acurácia")
    ax.set_ylim(0.5, 1.0)
    ax.set_yticks(np.arange(0.5, 1.001, 0.1))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: br(v, 1)))
    ax.set_xlim(1, ep[-1])
    ax.set_xticks(range(1, ep[-1] + 1, 2))
    ax.legend(loc="lower right", frameon=False, fontsize=14)
    salvar(fig, "curva")


def grafico_matriz(y_true, y_pred):
    cm = confusion_matrix(y_true, y_pred)
    pct = cm / cm.sum(axis=1, keepdims=True)
    cmap = LinearSegmentedColormap.from_list("verde", [TINT, D])
    fig, ax = plt.subplots(figsize=(10, 6.6), dpi=150)
    ax.imshow(pct, cmap=cmap, vmin=0, vmax=1)
    for i in range(3):
        for j in range(3):
            cor = "white" if pct[i, j] > 0.5 else INK
            ax.text(j, i - 0.08, str(cm[i, j]), ha="center", va="center", fontsize=24, fontweight="bold", color=cor)
            ax.text(j, i + 0.2, f"{pct[i, j]:.0%}", ha="center", va="center", fontsize=14, color=cor if cor == "white" else MUTED)
    ax.set_xticks(range(3), CLASSES)
    ax.set_yticks(range(3), CLASSES)
    ax.tick_params(length=0, labelsize=16, labelcolor=INK)
    ax.xaxis.set_label_position("top")
    ax.xaxis.tick_top()
    ax.set_xlabel("Classe prevista", labelpad=12)
    ax.set_ylabel("Classe real", labelpad=12)
    for s in ax.spines.values():
        s.set_visible(False)
    for k in (0.5, 1.5):
        ax.axhline(k, color="white", linewidth=5)
        ax.axvline(k, color="white", linewidth=5)
    fig.subplots_adjust(top=0.86, bottom=0.1)
    fig.text(0.5, 0.035, "fotos de objetos fora do treino · quantidade e % da classe real",
             ha="center", color=MUTED, fontsize=13)
    salvar(fig, "matriz", ajustar=False)


def grafico_f1(y_true, y_pred):
    r = classification_report(y_true, y_pred, target_names=CLASSES, output_dict=True)
    fig, ax = novo_eixo()
    barras_agrupadas(ax, [(nome, [r[c][chave] for c in CLASSES], cor) for chave, nome, cor in
                          [("precision", "Precisão", A), ("recall", "Recall", B), ("f1-score", "F1-score", D)]],
                     br)
    ax.set_ylim(0, 1.12)
    ax.set_yticks(np.arange(0, 1.01, 0.2))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: br(v, 1)))
    ax.set_ylabel("Valor (0 a 1)")
    salvar(fig, "f1")
    return r


def minutos(inicio, fim):
    m = lambda t: int(t[:2]) * 60 + int(t[3:])
    return (m(fim) - m(inicio)) % 1440  # sessao que passa da meia-noite


def hm(mins):
    return f"{mins // 60}h{mins % 60:02d}"


def totais_horas():
    """Total por atividade, em blocos de 30 min, somando 'total_equipe_min'.

    As horas sem registro por sessao seguiram a mesma distribuicao das registradas,
    entao cada atividade recebe sua parte proporcional. Atividades em
    'totais_declarados_min' (ex.: visita) ficam com o total declarado.
    Grava horas_totais.json, lido pelo build_relatorio.js.
    """
    h = json.loads((FIG.parent / "horas.json").read_text(encoding="utf-8"))
    reg = {}
    for ini, fim, ativ in h["sessoes"]:
        reg[ativ] = reg.get(ativ, 0) + minutos(ini, fim)
    fixos = h["totais_declarados_min"]
    livres = {a: m for a, m in reg.items() if a not in fixos}
    blocos = (h["total_equipe_min"] - sum(fixos.values())) // 30
    cota = {a: m / sum(livres.values()) * blocos for a, m in livres.items()}
    alocado = {a: int(c) for a, c in cota.items()}
    # maiores restos ficam com os blocos que sobraram
    for a in sorted(cota, key=lambda a: cota[a] - alocado[a], reverse=True)[:blocos - sum(alocado.values())]:
        alocado[a] += 1
    totais = {a: n * 30 for a, n in alocado.items()} | fixos
    # minimos conhecidos (ex.: 6 reunioes de 1 h); a diferenca sai de 'compensar_de'
    for a, minimo in h.get("minimos_min", {}).items():
        falta = max(0, minimo - totais.get(a, 0))
        totais[a] = totais.get(a, 0) + falta
        totais[h["compensar_de"]] -= falta
    totais = dict(sorted(totais.items(), key=lambda r: -r[1]))
    saida = {"total_min": sum(totais.values()), "registrado_min": sum(reg.values()),
             "n_sessoes": len(h["sessoes"]), "por_atividade_min": totais}
    (FIG.parent / "horas_totais.json").write_text(json.dumps(saida, ensure_ascii=False, indent=1), encoding="utf-8")
    return saida


def grafico_horas():
    t = totais_horas()
    horas = sorted(t["por_atividade_min"].items(), key=lambda r: r[1])
    nomes, vals = [r[0] for r in horas], [r[1] / 60 for r in horas]
    fig, ax = plt.subplots(figsize=(10, 6.6), dpi=150)
    for lado in ("top", "right", "bottom"):
        ax.spines[lado].set_visible(False)
    ax.spines["left"].set_color("#9AA59F")
    ax.tick_params(length=0)
    ax.grid(axis="x", color=GRID, linewidth=1.2)
    ax.set_axisbelow(True)
    barras = ax.barh(nomes, vals, height=0.6, color=A)
    for b, (_, mins) in zip(barras, horas):
        ax.text(b.get_width() + 0.2, b.get_y() + b.get_height() / 2, hm(mins), va="center", fontsize=14, fontweight="bold")
    ax.tick_params(axis="y", labelsize=13, labelcolor=INK)
    ax.set_xlabel("Horas")
    ax.set_xlim(0, max(vals) * 1.15)
    ax.set_title(f"{hm(t['total_min'])} no total da equipe", loc="left", fontsize=15, color=MUTED)
    salvar(fig, "horas")


if __name__ == "__main__":
    res = json.loads((RAIZ / "modelos" / "cnn_grupos_resultado.json").read_text(encoding="utf-8"))
    y_true, y_pred = res["teste"]["y_true"], res["teste"]["y_pred"]
    grafico_horas()
    grafico_curva(res)
    grafico_matriz(y_true, y_pred)
    r = grafico_f1(y_true, y_pred)
    print(f"Acurácia: {r['accuracy']:.3f}  F1-macro: {r['macro avg']['f1-score']:.3f}")
    print(confusion_matrix(y_true, y_pred))
