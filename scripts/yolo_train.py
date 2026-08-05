"""Treina YOLOv8 para deteccao de residuos plasticos (PET/HDPE/PP) na esteira.

Requer anotacoes bounding-box populadas em yolo/dataset/{images,labels}/{train,val}.
Ver yolo/README.md para como anotar.
"""
from pathlib import Path

from ultralytics import YOLO

YOLO_DIR = Path(__file__).resolve().parent.parent / "yolo"
DATA_YAML = YOLO_DIR / "data.yaml"


def main():
    modelo = YOLO(str(YOLO_DIR / "yolov8n.pt"))  # nano: mais rapido, ideal para prototipagem/esteira

    modelo.train(
        data=str(DATA_YAML),
        epochs=100,
        imgsz=640,
        batch=16,
        patience=20,
        project=str(YOLO_DIR / "runs"),
        name="deteccao_plastico",
    )

    metrics = modelo.val()
    print(f"mAP50: {metrics.box.map50:.3f}")
    print(f"mAP50-95: {metrics.box.map:.3f}")


if __name__ == "__main__":
    main()
