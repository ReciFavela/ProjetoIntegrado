"""Classificador de plástico via ONNX Runtime (leve: não precisa do PyTorch)."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

from . import config


@dataclass(frozen=True)
class Previsao:
    classe: str
    confianca: float  # 0.0 a 1.0


def preprocessar(imagem: Image.Image) -> np.ndarray:
    """Imagem PIL -> array float32 (3, 224, 224) normalizado como na ImageNet.

    Mesmo pré-processamento usado no treino (Resize + ToTensor + Normalize).
    """
    img = imagem.convert("RGB").resize((config.TAMANHO_IMAGEM,) * 2, Image.BILINEAR)
    arr = np.asarray(img, dtype=np.float32) / 255.0
    arr = (arr - np.array(config.MEDIA_IMAGENET, np.float32)) / np.array(config.DESVIO_IMAGENET, np.float32)
    return arr.transpose(2, 0, 1)


def _softmax(x: np.ndarray) -> np.ndarray:
    e = np.exp(x - x.max(axis=1, keepdims=True))
    return e / e.sum(axis=1, keepdims=True)


class Classificador:
    """Carrega o modelo uma vez e classifica imagens em lotes."""

    def __init__(self, caminho_onnx: Path, caminho_classes: Path | None = None,
                 confianca_minima: float = config.CONFIANCA_MINIMA_PADRAO):
        import onnxruntime as ort  # import tardio: acelera --help

        self.confianca_minima = confianca_minima
        self.classes = self._ler_classes(caminho_classes)
        self._sessao = ort.InferenceSession(str(caminho_onnx), providers=["CPUExecutionProvider"])
        self._entrada = self._sessao.get_inputs()[0].name

    @staticmethod
    def _ler_classes(caminho: Path | None) -> list[str]:
        if caminho and Path(caminho).is_file():
            return list(json.loads(Path(caminho).read_text(encoding="utf-8"))["classes"])
        return list(config.CLASSES_PADRAO)

    def prever_lote(self, imagens: list[Image.Image]) -> list[Previsao]:
        if not imagens:
            return []
        x = np.stack([preprocessar(i) for i in imagens])
        probs = _softmax(self._sessao.run(None, {self._entrada: x})[0])
        saida = []
        for p in probs:
            k = int(p.argmax())
            classe = self.classes[k] if p[k] >= self.confianca_minima else config.CLASSE_INDEFINIDA
            saida.append(Previsao(classe, float(p[k])))
        return saida

    def prever(self, imagem: Image.Image) -> Previsao:
        return self.prever_lote([imagem])[0]
