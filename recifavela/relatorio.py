"""Geração de CSV e relatório HTML (sem dependências pesadas)."""
from __future__ import annotations

import csv
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
from html import escape
from pathlib import Path

# Colunas do arquivo frames.csv.
CAMPOS_FRAMES = ["video", "data_video", "segundo", "classe", "confianca"]

# Estilo (aparência) da página do relatório.
_CSS = """
body{font-family:system-ui,sans-serif;max-width:860px;margin:2rem auto;padding:0 1rem;color:#222}
table{border-collapse:collapse;width:100%;margin-bottom:1.5rem}
th,td{border-bottom:1px solid #ddd;padding:.5rem;text-align:left}th{background:#f3f3f3}
.barra{display:inline-block;width:120px;height:10px;background:#eee;vertical-align:middle}
.barra span{display:block;height:100%;background:#2e8b57}
"""


@dataclass
class Registro:
    """Resultado de um frame: de qual vídeo veio, em que segundo e o que o modelo disse."""
    video: str
    data_video: datetime
    segundo: float
    classe: str
    confianca: float


def salvar_frames_csv(registros: list[Registro], destino: Path) -> None:
    """Salva uma linha por frame analisado."""
    # utf-8-sig: o Excel abre sem bagunçar os acentos
    with destino.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(CAMPOS_FRAMES)
        for r in registros:
            w.writerow([r.video, r.data_video.isoformat(sep=" ", timespec="seconds"),
                        f"{r.segundo:.1f}", r.classe, f"{r.confianca:.3f}"])


def resumo_por_dia(registros: list[Registro]) -> dict[str, Counter]:
    """Conta quantos frames de cada plástico houve em cada dia."""
    dias: dict[str, Counter] = defaultdict(Counter)
    for r in registros:
        dias[r.data_video.strftime("%Y-%m-%d")][r.classe] += 1
    return dict(sorted(dias.items()))  # dias em ordem


def salvar_resumo_csv(registros: list[Registro], classes: list[str], destino: Path) -> None:
    """Salva a tabela de totais por dia (uma linha por dia)."""
    with destino.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["dia", *classes, "INDEFINIDO", "total"])
        for dia, c in resumo_por_dia(registros).items():
            w.writerow([dia, *[c[k] for k in classes], c["INDEFINIDO"], sum(c.values())])


def _barra(parte: int, total: int) -> str:
    """Desenha a barrinha verde de porcentagem do relatório."""
    pct = 100 * parte / total if total else 0
    return f'<div class="barra"><span style="width:{pct:.1f}%"></span></div> {pct:.1f}%'


def gerar_html(registros: list[Registro], classes: list[str], pasta: Path, dias: int,
               falhas: list[tuple[str, str]], destino: Path) -> None:
    """Cria o relatorio.html, que abre no navegador."""
    total = len(registros)
    geral = Counter(r.classe for r in registros)  # total de cada plástico
    colunas = [*classes, "INDEFINIDO"]

    # Tabela 1: total por tipo de plástico.
    linhas_geral = "".join(
        f"<tr><td>{escape(c)}</td><td>{geral[c]}</td><td>{_barra(geral[c], total)}</td></tr>"
        for c in colunas)
    # Tabela 2: total por dia.
    linhas_dia = ""
    for dia, c in resumo_por_dia(registros).items():
        celulas = "".join(f"<td>{c[k]}</td>" for k in colunas)
        linhas_dia += f"<tr><td>{dia}</td>{celulas}<td>{sum(c.values())}</td></tr>"
    cabecalho_dia = "".join(f"<th>{escape(c)}</th>" for c in colunas)

    # Lista de vídeos que deram erro (só aparece se houver algum).
    bloco_falhas = ""
    if falhas:
        itens = "".join(f"<li>{escape(n)} — {escape(m)}</li>" for n, m in falhas)
        bloco_falhas = f"<h2>Vídeos com problema</h2><ul>{itens}</ul>"

    # Monta a página completa e salva o arquivo.
    destino.write_text(
        '<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">'
        f"<title>Relatório ReciFavela</title><style>{_CSS}</style></head><body>"
        "<h1>Relatório de plásticos</h1>"
        f"<p>Pasta: <code>{escape(str(pasta))}</code><br>Período: últimos {dias} dias<br>"
        f"Gerado em {datetime.now():%d/%m/%Y %H:%M}<br>Frames analisados: <b>{total}</b></p>"
        "<h2>Total por tipo de plástico</h2>"
        f"<table><tr><th>Tipo</th><th>Frames</th><th>Proporção</th></tr>{linhas_geral}</table>"
        "<h2>Por dia</h2>"
        f"<table><tr><th>Dia</th>{cabecalho_dia}<th>Total</th></tr>{linhas_dia}</table>"
        f"{bloco_falhas}"
        '<p><small>Cada "frame" é uma foto tirada do vídeo a cada poucos segundos. '
        '"INDEFINIDO" = o modelo não teve certeza.</small></p></body></html>',
        encoding="utf-8")
