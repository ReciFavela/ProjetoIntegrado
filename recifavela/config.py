"""Configuração central do projeto.

Tudo que é "número mágico" ou caminho fica aqui, num lugar só.
Valores podem ser trocados por variáveis de ambiente (ou arquivo ``.env``).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

# Raiz do projeto. Quando rodando como .exe (PyInstaller), usa a pasta do executável.
if getattr(sys, "frozen", False):
    PASTA_APP = Path(sys.executable).resolve().parent
    PASTA_RECURSOS = Path(getattr(sys, "_MEIPASS", PASTA_APP))  # arquivos embutidos no .exe
else:
    PASTA_APP = Path(__file__).resolve().parent.parent
    PASTA_RECURSOS = PASTA_APP

try:  # .env é opcional
    from dotenv import load_dotenv

    load_dotenv(PASTA_APP / ".env")
except ImportError:  # pragma: no cover
    pass

# --- Imagem / modelo --------------------------------------------------------
# O modelo foi treinado com fotos de 224x224 pixels.
TAMANHO_IMAGEM = 224
# Média e desvio das cores usados no treino (padrão ImageNet). Precisam ser iguais aqui.
MEDIA_IMAGENET = (0.485, 0.456, 0.406)
DESVIO_IMAGENET = (0.229, 0.224, 0.225)
CLASSES_PADRAO = ("HDPE", "PET", "PP")
# Nomes dos arquivos do modelo (ficam na pasta "modelos").
NOME_MODELO_ONNX = "classificador.onnx"
NOME_CLASSES = "classes.json"

# --- Análise de gravações ---------------------------------------------------
# Tipos de arquivo aceitos.
EXTENSOES_VIDEO = (".mp4", ".avi", ".mov", ".mkv", ".wmv", ".m4v")
EXTENSOES_IMAGEM = (".jpg", ".jpeg", ".png", ".bmp", ".webp")
DIAS_PADRAO = 7  # analisa os vídeos dos últimos N dias
INTERVALO_SEGUNDOS_PADRAO = 2.0  # analisa 1 frame a cada N segundos de vídeo
CONFIANCA_MINIMA_PADRAO = 0.60  # abaixo disso o frame vira "INDEFINIDO"
TAMANHO_LOTE = 32  # quantos frames o modelo classifica de uma vez
CLASSE_INDEFINIDA = "INDEFINIDO"  # nome usado quando o modelo não tem certeza

# --- Bancos (opcional, só para o worker em infra/) --------------------------
# Endereços dos bancos de dados. O programa principal não usa.
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB = os.getenv("MONGO_DB", "recifavela")
INFLUX_URL = os.getenv("INFLUX_URL", "http://localhost:8086")
INFLUX_TOKEN = os.getenv("INFLUX_TOKEN", "")
INFLUX_ORG = os.getenv("INFLUX_ORG", "recifavela")
INFLUX_BUCKET = os.getenv("INFLUX_BUCKET", "classificacoes")


def localizar_modelo(pasta: Path | None = None) -> tuple[Path, Path]:
    """Procura ``classificador.onnx`` e ``classes.json``.

    Ordem: pasta pedida -> ao lado do executável (``modelos/``) -> embutido no .exe.
    """
    candidatas = [pasta] if pasta else []
    candidatas += [PASTA_APP / "modelos", PASTA_RECURSOS / "modelos"]
    # Usa a primeira pasta que tiver o modelo.
    for c in candidatas:
        if c and (c / NOME_MODELO_ONNX).is_file():
            return c / NOME_MODELO_ONNX, c / NOME_CLASSES
    raise FileNotFoundError(
        f"Não achei '{NOME_MODELO_ONNX}'. Coloque-o na pasta 'modelos' ao lado do programa "
        "ou use --modelo <pasta>."
    )
