import os
import time
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

import numpy as np
from PIL import Image
from tqdm import tqdm
from pymongo import MongoClient, ASCENDING
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

IMG_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
IMG_SIZE = (224, 224)


def env(chave, padrao=None):
    val = os.environ.get(chave, padrao)
    if val is None:
        raise EnvironmentError(f"Variável {chave!r} não configurada")
    return val


# ---------------------------------------------------------------------------
# Fontes de imagem
# ---------------------------------------------------------------------------

def source_batch(dataset_root: Path, delay: float) -> Iterator[dict]:
    label_map = {}
    proximo_label = 0

    arquivos = sorted(p for p in dataset_root.rglob("*")
                      if p.suffix.lower() in IMG_EXTS and p.is_file())
    log.info("%d imagens encontradas", len(arquivos))

    for path in tqdm(arquivos, desc="Ingerindo", unit="img"):
        classe = path.parent.name if path.parent != dataset_root else "Geral"

        if classe not in label_map:
            label_map[classe] = proximo_label
            proximo_label += 1

        try:
            img = Image.open(path).convert("RGB").resize(IMG_SIZE, Image.LANCZOS)
            array = np.array(img, dtype=np.float32) / 255.0
        except Exception as e:
            log.error("Erro ao ler %s: %s", path.name, e)
            continue

        yield {
            "array": array,
            "arquivo": path.name,
            "caminho": str(path),
            "classe": classe,
            "label": label_map[classe],
            "tamanho_bytes": path.stat().st_size,
            "ts": datetime.now(timezone.utc),
        }

        time.sleep(delay)


def source_camera(device, classe: str, delay: float) -> Iterator[dict]:
    import cv2

    cap = cv2.VideoCapture(device)
    if not cap.isOpened():
        raise RuntimeError(f"Não foi possível abrir câmera: {device}")

    log.info("Câmera %s aberta — capturando frames", device)
    contador = 0

    try:
        while True:
            ret, bgr = cap.read()
            if not ret:
                log.warning("Câmera encerrou ou perdeu conexão")
                break

            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(rgb).resize(IMG_SIZE, Image.LANCZOS)
            array = np.array(img, dtype=np.float32) / 255.0

            contador += 1
            yield {
                "array": array,
                "arquivo": f"frame_{contador:08d}.jpg",
                "caminho": f"camera:{device}",
                "classe": classe,
                "label": 0,
                "tamanho_bytes": bgr.nbytes,
                "ts": datetime.now(timezone.utc),
            }

            time.sleep(delay)
    finally:
        cap.release()


def fonte_de_frames() -> Iterator[dict]:
    modo = env("SOURCE_MODE", "batch")
    delay = float(env("FRAME_DELAY", "0.1"))

    if modo == "batch":
        root = Path(env("DATASET_PATH", "./dataset"))
        if not root.exists():
            raise FileNotFoundError(f"Dataset não encontrado: {root}")
        return source_batch(root, delay)

    if modo == "camera":
        device = env("CAMERA_DEVICE", "0")
        device = int(device) if device.isdigit() else device
        classe = env("CAMERA_CLASS", "Plastico")
        return source_camera(device, classe, delay)

    raise ValueError(f"SOURCE_MODE inválido: {modo!r}")


# ---------------------------------------------------------------------------
# Conexões com os bancos
# ---------------------------------------------------------------------------

def conectar_mongo():
    col = (MongoClient(env("MONGO_URI"), serverSelectionTimeoutMS=10_000)
           [env("MONGO_DB", "recifavela")]
           [env("MONGO_COLLECTION", "imagens")])
    col.database.client.admin.command("ping")
    col.create_index([("classe", ASCENDING), ("processado_em", ASCENDING)])
    col.create_index("arquivo", unique=True)
    log.info("MongoDB pronto")
    return col


def conectar_influx():
    org = env("INFLUX_ORG", "recifavela")
    bucket = env("INFLUX_BUCKET", "plasticos")
    client = InfluxDBClient(url=env("INFLUX_URL"), token=env("INFLUX_TOKEN"), org=org)
    client.ping()
    write_api = client.write_api(write_options=SYNCHRONOUS)
    log.info("InfluxDB pronto — bucket: %s", bucket)
    return write_api, org, bucket


# ---------------------------------------------------------------------------
# Gravação
# ---------------------------------------------------------------------------

def salvar_mongo(col, frame: dict) -> bool:
    doc = {k: frame[k] for k in ("arquivo", "caminho", "classe", "label", "tamanho_bytes")}
    doc["shape"] = list(frame["array"].shape)
    doc["processado_em"] = frame["ts"]
    try:
        col.update_one({"arquivo": frame["arquivo"]}, {"$set": doc}, upsert=True)
        return True
    except Exception as e:
        log.warning("MongoDB: falhou em %s — %s", frame["arquivo"], e)
        return False


def salvar_influx(write_api, org, bucket, frame: dict) -> bool:
    ponto = (
        Point("classificacoes")
        .tag("classe", frame["classe"])
        .field("contagem", 1)
        .time(frame["ts"], WritePrecision.SECONDS)
    )
    try:
        write_api.write(bucket=bucket, org=org, record=ponto)
        return True
    except Exception as e:
        log.warning("InfluxDB: falhou em %s — %s", frame["arquivo"], e)
        return False


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    col = conectar_mongo()
    write_api, org, bucket = conectar_influx()

    ok_mongo = ok_influx = total = 0

    for frame in fonte_de_frames():
        total += 1
        if salvar_mongo(col, frame):
            ok_mongo += 1
        if salvar_influx(write_api, org, bucket, frame):
            ok_influx += 1

    log.info("Pronto — %d frames | MongoDB: %d | InfluxDB: %d", total, ok_mongo, ok_influx)


if __name__ == "__main__":
    main()
