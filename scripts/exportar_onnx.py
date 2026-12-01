"""Converte o checkpoint PyTorch treinado em ONNX (usado pelo programa de análise).

Uso (na raiz do repo, precisa de PyTorch):
    python scripts/exportar_onnx.py
    python scripts/exportar_onnx.py --checkpoint modelos/cnn_plastic_grupos.pth --saida modelos

Gera: <saida>/classificador.onnx e <saida>/classes.json
Depois confere se ONNX e PyTorch dão a mesma resposta (aborta se divergir).
"""
# Por que ONNX? O programa final roda com ONNX Runtime, que é bem menor que o PyTorch.
# Assim o .exe fica leve e roda em qualquer computador.
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torchvision.models as models

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))  # permite importar o pacote recifavela
from recifavela import config  # noqa: E402


def criar_modelo(n_classes: int) -> nn.Module:
    """Mesma arquitetura de scripts/treinar_cnn_grupos.py (ResNet50 + cabeça densa)."""
    m = models.resnet50(weights=None)
    m.fc = nn.Sequential(nn.Dropout(0.5), nn.Linear(2048, 512), nn.ReLU(), nn.Dropout(0.3),
                         nn.Linear(512, n_classes))
    return m


def main() -> None:
    # Opções do terminal.
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--checkpoint", type=Path, default=RAIZ / "modelos" / "cnn_plastic_grupos.pth")
    ap.add_argument("--saida", type=Path, default=RAIZ / "modelos")
    ap.add_argument("--classes", nargs="+", default=list(config.CLASSES_PADRAO))
    args = ap.parse_args()

    # Carrega o modelo treinado.
    modelo = criar_modelo(len(args.classes))
    modelo.load_state_dict(torch.load(args.checkpoint, map_location="cpu"))
    modelo.eval()  # modo de uso (desliga partes que só servem no treino)

    # Exporta para ONNX. "lote" variável: aceita qualquer quantidade de imagens de uma vez.
    args.saida.mkdir(parents=True, exist_ok=True)
    onnx_path = args.saida / config.NOME_MODELO_ONNX
    exemplo = torch.randn(1, 3, config.TAMANHO_IMAGEM, config.TAMANHO_IMAGEM)
    torch.onnx.export(modelo, exemplo, onnx_path, input_names=["imagem"], output_names=["logits"],
                      dynamic_axes={"imagem": {0: "lote"}, "logits": {0: "lote"}},
                      opset_version=17, dynamo=False)
    # Salva os nomes das classes junto.
    (args.saida / config.NOME_CLASSES).write_text(
        json.dumps({"classes": args.classes}, ensure_ascii=False, indent=2), encoding="utf-8")

    # conferência PyTorch x ONNX: as duas versões precisam dar a mesma resposta
    import onnxruntime as ort
    x = torch.randn(4, 3, config.TAMANHO_IMAGEM, config.TAMANHO_IMAGEM)
    esperado = modelo(x).detach().numpy()
    obtido = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"]).run(
        None, {"imagem": x.numpy()})[0]
    erro = float(np.abs(esperado - obtido).max())
    print(f"Erro máximo PyTorch x ONNX: {erro:.2e}")
    if erro > 1e-3:
        sys.exit("ONNX diverge do PyTorch — não use este arquivo.")
    print(f"OK: {onnx_path} ({onnx_path.stat().st_size / 1e6:.0f} MB)")


if __name__ == "__main__":
    main()
