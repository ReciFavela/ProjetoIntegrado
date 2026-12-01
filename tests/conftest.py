"""Fixtures: modelo ONNX minúsculo (sem treino) e vídeo sintético."""
# Fixtures são "peças prontas" que os testes recebem como parâmetro.
# Assim os testes rodam rápido, sem precisar do modelo real nem de vídeos reais.
import json

import cv2
import numpy as np
import onnx
import pytest
from onnx import TensorProto, helper, numpy_helper


@pytest.fixture
def pasta_modelo(tmp_path):
    """Modelo de brinquedo: média dos canais RGB -> 3 logits. Frame vermelho => classe 0 (HDPE)."""
    # Monta um modelo ONNX simples à mão: tira a média de cada cor e multiplica por 20.
    pesos = numpy_helper.from_array(np.eye(3, dtype=np.float32) * 20, "W")
    nos = [
        helper.make_node("GlobalAveragePool", ["imagem"], ["m"]),
        helper.make_node("Flatten", ["m"], ["f"], axis=1),
        helper.make_node("MatMul", ["f", "W"], ["logits"]),
    ]
    g = helper.make_graph(
        nos, "toy",
        [helper.make_tensor_value_info("imagem", TensorProto.FLOAT, ["lote", 3, 224, 224])],
        [helper.make_tensor_value_info("logits", TensorProto.FLOAT, ["lote", 3])],
        [pesos])
    m = helper.make_model(g, opset_imports=[helper.make_opsetid("", 17)])
    m.ir_version = 9
    # Salva o modelo e o classes.json numa pasta temporária.
    pasta = tmp_path / "modelo"
    pasta.mkdir()
    onnx.save(m, pasta / "classificador.onnx")
    (pasta / "classes.json").write_text(json.dumps({"classes": ["HDPE", "PET", "PP"]}))
    return pasta


@pytest.fixture
def criar_video():
    """Devolve uma função que cria um vídeo pequeno de uma cor só."""
    def _criar(caminho, cor_bgr, segundos=3, fps=10):
        w = cv2.VideoWriter(str(caminho), cv2.VideoWriter_fourcc(*"mp4v"), fps, (64, 48))
        quadro = np.full((48, 64, 3), cor_bgr, np.uint8)
        for _ in range(segundos * fps):
            w.write(quadro)
        w.release()
        return caminho
    return _criar
