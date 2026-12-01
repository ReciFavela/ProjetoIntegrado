"""Treina YOLOv8 para deteccao de residuos plasticos (PET/HDPE/PP) na esteira.

Requer anotacoes bounding-box populadas em yolo/dataset/{images,labels}/{train,val}.
Ver yolo/README.md para como anotar.
"""
from pathlib import Path

from ultralytics import YOLO

YOLO_DIR = Path(__file__).resolve().parent.parent / "yolo"
DATA_YAML = YOLO_DIR / "data.yaml"  # gerado por scripts/yolo_prepare_dataset.py


def main():
    modelo = YOLO(str(YOLO_DIR / "yolov8n.pt"))  # nano: mais rapido, ideal para prototipagem/esteira

    modelo.train(
        data=str(DATA_YAML),
        epochs=100,  # voltas máximas no dataset
        imgsz=640,  # tamanho das imagens no treino
        batch=16,  # fotos por passo
        patience=20,  # para antes se não melhorar em 20 voltas
        project=str(YOLO_DIR / "runs"),  # onde salvar os resultados
        name="deteccao_plastico",
    )

    # Mede a qualidade na validação (mAP: quanto maior, melhor; vai de 0 a 1).
    metrics = modelo.val()
    print(f"mAP50: {metrics.box.map50:.3f}")
    print(f"mAP50-95: {metrics.box.map:.3f}")


if __name__ == "__main__":
    main()
