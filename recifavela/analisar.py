"""Programa principal: analisa as gravações da última semana de uma pasta.

Exemplo:
    recifavela-analisar --pasta D:\\gravacoes
"""
# Passo a passo do programa:
#   1. Acha os vídeos recentes na pasta.
#   2. De cada vídeo, tira uma foto (frame) a cada N segundos.
#   3. O modelo diz qual plástico aparece em cada foto.
#   4. Salva tudo em CSV e gera um relatório HTML.
from __future__ import annotations

import argparse
import logging
import sys
from datetime import datetime
from pathlib import Path

from . import __version__, config
from .inferencia import Classificador
from .relatorio import Registro, gerar_html, salvar_frames_csv, salvar_resumo_csv
from .videos import Gravacao, extrair_frames, listar_gravacoes

# Usado para escrever mensagens na tela (com horário).
log = logging.getLogger("recifavela")


def criar_parser() -> argparse.ArgumentParser:
    """Define as opções que podem ser passadas no terminal (--pasta, --dias, ...)."""
    p = argparse.ArgumentParser(prog="recifavela-analisar", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--pasta", type=Path, required=True,
                   help="pasta com as gravações (busca em subpastas também)")
    p.add_argument("--dias", type=int, default=config.DIAS_PADRAO,
                   help="quantos dias para trás (padrão: %(default)s)")
    p.add_argument("--intervalo", type=float, default=config.INTERVALO_SEGUNDOS_PADRAO,
                   help="analisar 1 frame a cada N segundos de vídeo (padrão: %(default)s)")
    p.add_argument("--confianca-minima", type=float, default=config.CONFIANCA_MINIMA_PADRAO,
                   help="abaixo disso o frame é 'INDEFINIDO' (padrão: %(default)s)")
    p.add_argument("--saida", type=Path, default=None,
                   help="pasta dos resultados (padrão: ./resultados_AAAA-MM-DD)")
    p.add_argument("--modelo", type=Path, default=None,
                   help="pasta com classificador.onnx e classes.json")
    p.add_argument("--versao", action="version", version=f"%(prog)s {__version__}")
    return p


def analisar_video(g: Gravacao, nome: str, clf: Classificador, intervalo: float) -> list[Registro]:
    """Classifica um vídeo inteiro (em lotes) e devolve um registro por frame."""
    registros: list[Registro] = []
    # Guarda os frames aqui até juntar um lote. Classificar vários de uma vez é mais rápido.
    tempos, imagens = [], []

    def descarregar() -> None:
        # Manda o lote atual para o modelo, guarda as respostas e esvazia o lote.
        for t, prev in zip(tempos, clf.prever_lote(imagens)):
            registros.append(Registro(nome, g.data, t, prev.classe, prev.confianca))
        tempos.clear()
        imagens.clear()

    for t, img in extrair_frames(g.caminho, intervalo):
        tempos.append(t)
        imagens.append(img)
        if len(imagens) >= config.TAMANHO_LOTE:  # lote cheio: classifica
            descarregar()
    descarregar()  # classifica o que sobrou no último lote
    return registros


def analisar(args: argparse.Namespace) -> int:
    """Faz a análise completa. Devolve 0 se deu certo e 2 se houve erro."""
    # Confere se a pasta existe e se o modelo foi encontrado.
    if not args.pasta.is_dir():
        log.error("Pasta não encontrada: %s", args.pasta)
        return 2
    try:
        onnx, classes_json = config.localizar_modelo(args.modelo)
    except FileNotFoundError as e:
        log.error("%s", e)
        return 2

    # Procura os vídeos dos últimos dias.
    gravacoes = listar_gravacoes(args.pasta, args.dias)
    if not gravacoes:
        log.warning("Nenhum vídeo dos últimos %d dias em %s", args.dias, args.pasta)
        return 0
    log.info("%d vídeo(s) encontrado(s). Carregando modelo...", len(gravacoes))

    # Carrega o modelo uma única vez e cria a pasta de resultados.
    clf = Classificador(onnx, classes_json, args.confianca_minima)
    saida = args.saida or Path(f"resultados_{datetime.now():%Y-%m-%d}")
    saida.mkdir(parents=True, exist_ok=True)

    # Analisa vídeo por vídeo.
    registros: list[Registro] = []
    falhas: list[tuple[str, str]] = []  # vídeos que deram erro (nome, motivo)
    for n, g in enumerate(gravacoes, 1):
        log.info("[%d/%d] %s", n, len(gravacoes), g.caminho.name)
        try:
            nome = str(g.caminho.relative_to(args.pasta))
            registros += analisar_video(g, nome, clf, args.intervalo)
        except Exception as e:  # um vídeo ruim não pode derrubar a semana inteira
            log.warning("  falhou: %s", e)
            falhas.append((g.caminho.name, str(e)))

    # Salva os resultados.
    salvar_frames_csv(registros, saida / "frames.csv")  # uma linha por frame
    salvar_resumo_csv(registros, clf.classes, saida / "resumo_por_dia.csv")  # totais por dia
    gerar_html(registros, clf.classes, args.pasta, args.dias, falhas, saida / "relatorio.html")
    log.info("Pronto! %d frames analisados. Abra: %s", len(registros), (saida / "relatorio.html").resolve())
    return 0


def main(argv: list[str] | None = None) -> int:
    """Ponto de entrada: configura as mensagens na tela, lê as opções e roda a análise."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    return analisar(criar_parser().parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
