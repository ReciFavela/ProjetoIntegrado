"""Busca de gravações recentes e extração de frames."""
from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterator

import cv2
from PIL import Image

from . import config


@dataclass(frozen=True)
class Gravacao:
    """Um vídeo encontrado na pasta."""
    caminho: Path
    data: datetime  # data de modificação do arquivo


def listar_gravacoes(pasta: Path, dias: int = config.DIAS_PADRAO,
                     extensoes: tuple[str, ...] = config.EXTENSOES_VIDEO,
                     agora: float | None = None) -> list[Gravacao]:
    """Vídeos (em subpastas também) modificados nos últimos ``dias`` dias, do mais antigo ao mais novo."""
    # Data limite: só entram vídeos mais novos que isso. (86400 = segundos em um dia)
    limite = (agora if agora is not None else time.time()) - dias * 86400
    achadas = []
    # Olha todos os arquivos da pasta e das subpastas.
    for p in pasta.rglob("*"):
        if p.is_file() and p.suffix.lower() in extensoes:  # só arquivos de vídeo
            mtime = p.stat().st_mtime  # data em que o arquivo foi salvo
            if mtime >= limite:
                achadas.append(Gravacao(p, datetime.fromtimestamp(mtime)))
    return sorted(achadas, key=lambda g: g.data)


def extrair_frames(caminho: Path, intervalo_s: float = config.INTERVALO_SEGUNDOS_PADRAO
                   ) -> Iterator[tuple[float, Image.Image]]:
    """Gera ``(segundo, imagem)`` a cada ``intervalo_s`` segundos.

    Pula quadros com ``grab()`` (barato) e só decodifica os que serão analisados.
    Levanta ``OSError`` se o vídeo não abrir.
    """
    cap = cv2.VideoCapture(str(caminho))
    try:
        if not cap.isOpened():
            raise OSError(f"não consegui abrir o vídeo: {caminho}")
        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0  # quadros por segundo (25 se o vídeo não informar)
        passo = max(1, round(fps * intervalo_s))  # pega 1 quadro a cada "passo" quadros
        i = 0  # número do quadro atual
        while cap.grab():  # avança um quadro (para quando o vídeo acaba)
            if i % passo == 0:
                ok, frame = cap.retrieve()  # lê a imagem desse quadro
                if ok:
                    # O OpenCV usa cores em BGR; converte para RGB antes de entregar.
                    yield i / fps, Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            i += 1
    finally:
        cap.release()  # fecha o vídeo mesmo se der erro
