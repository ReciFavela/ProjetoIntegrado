"""Gera yolo/dataset/{images,labels}/{train,val} a partir de dataset/ + inventario.csv.

Usa bounding box de quadro-inteiro (a imagem inteira e o objeto) como rotulo,
porque o dataset atual so tem classificacao por imagem, nao anotacao manual de
caixa. Serve para treinar/testar o pipeline YOLO de ponta a ponta agora. Quando
houver anotacao manual real (Roboflow/LabelImg/CVAT), sobrescreva os .txt em
yolo/dataset/labels/ com as caixas de verdade -- vai treinar deteccao localizada
de verdade em vez de "objeto ocupa o frame todo".
"""
import shutil
from pathlib import Path

import pandas as pd
import yaml
from sklearn.model_selection import train_test_split

RAIZ = Path(__file__).resolve().parent.parent
INVENTARIO = RAIZ / "dados_processados" / "inventario.csv"  # lista de fotos (gerada na Parte 1)
YOLO_DIR = RAIZ / "yolo"
DATASET_DIR = YOLO_DIR / "dataset"

# caixa cobrindo quase todo o frame (rotulo fraco, ver docstring)
# Formato YOLO: centro_x centro_y largura altura (de 0 a 1).
BOX = "0.5 0.5 0.98 0.98"


def limpar(pasta):
    """Apaga os arquivos antigos da pasta (mantém o .gitkeep)."""
    for f in pasta.glob("*"):
        if f.name != ".gitkeep":
            f.unlink()


def main():
    inventario = pd.read_csv(INVENTARIO)

    # Nomes das classes na ordem do número do rótulo (0, 1, 2).
    nomes_classes = (
        inventario.drop_duplicates("label").sort_values("label")["classe"].tolist()
    )

    # Separa 80% para treino e 20% para validação, mantendo a proporção de cada classe.
    treino, val = train_test_split(
        inventario, test_size=0.2, random_state=42, stratify=inventario["label"],
    )

    for split, df in [("train", treino), ("val", val)]:
        img_dir = DATASET_DIR / "images" / split
        lbl_dir = DATASET_DIR / "labels" / split
        limpar(img_dir)
        limpar(lbl_dir)

        for _, linha in df.iterrows():
            # Copia a foto.
            origem = RAIZ / linha["caminho"]
            destino_img = img_dir / linha["arquivo"]
            shutil.copyfile(origem, destino_img)

            # Cria o .txt do rótulo, com o mesmo nome da foto: "classe caixa".
            destino_lbl = lbl_dir / (Path(linha["arquivo"]).stem + ".txt")
            destino_lbl.write_text(f"{linha['label']} {BOX}\n")

        print(f"{split}: {len(df)} imagens")

    # Cria o data.yaml, que diz ao YOLO onde estão as fotos e os nomes das classes.
    data_yaml = {
        "path": "yolo/dataset",
        "train": "images/train",
        "val": "images/val",
        "names": {i: nome for i, nome in enumerate(nomes_classes)},
    }
    with open(YOLO_DIR / "data.yaml", "w", encoding="utf-8") as f:
        f.write(
            "# Gerado por scripts/yolo_prepare_dataset.py -- rotulos de quadro-inteiro.\n"
            "# Reexecute o script apos mudar dataset/ ou rode a Parte 1 de novo antes.\n"
        )
        yaml.dump(data_yaml, f, allow_unicode=True, sort_keys=False)

    print(f"Classes: {nomes_classes}")
    print(f"data.yaml atualizado: {YOLO_DIR / 'data.yaml'}")


if __name__ == "__main__":
    main()
