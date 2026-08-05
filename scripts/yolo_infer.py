"""Inferencia YOLOv8 em imagem, video ou webcam (esteira ao vivo).

Uso:
    python scripts/yolo_infer.py --source 0                     # webcam
    python scripts/yolo_infer.py --source video.mp4
    python scripts/yolo_infer.py --source imagem.jpg
    python scripts/yolo_infer.py --source imagem.jpg --pesos yolo/runs/deteccao_plastico/weights/best.pt
"""
import argparse
from pathlib import Path

from ultralytics import YOLO

YOLO_DIR = Path(__file__).resolve().parent.parent / "yolo"
PESOS_PADRAO = YOLO_DIR / "runs" / "deteccao_plastico" / "weights" / "best.pt"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, help="imagem, video, ou indice de webcam (ex: 0)")
    parser.add_argument("--pesos", default=str(PESOS_PADRAO), help="caminho para pesos treinados (best.pt)")
    parser.add_argument("--conf", type=float, default=0.5, help="limiar de confianca")
    args = parser.parse_args()

    fonte = int(args.source) if args.source.isdigit() else args.source

    modelo = YOLO(args.pesos)
    resultados = modelo.predict(source=fonte, conf=args.conf, show=True, stream=True)

    for r in resultados:
        for box in r.boxes:
            classe = modelo.names[int(box.cls)]
            conf = float(box.conf)
            print(f"{classe}: {conf:.2f}")


if __name__ == "__main__":
    main()
