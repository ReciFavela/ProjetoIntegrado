"""Testes automáticos do programa. Rodar com: python -m pytest tests"""
import csv
import os
import time

import pytest
from PIL import Image

from recifavela import analisar, config, videos
from recifavela.inferencia import Classificador, preprocessar


def test_preprocessar_formato():
    """A imagem preparada para o modelo tem o tamanho e o tipo certos."""
    arr = preprocessar(Image.new("RGB", (100, 50), (255, 0, 0)))
    assert arr.shape == (3, 224, 224) and arr.dtype.name == "float32"


def test_listar_gravacoes_filtra_por_data(tmp_path):
    """Só entram vídeos recentes. Vídeos velhos e arquivos que não são vídeo ficam de fora."""
    novo, velho, outro = tmp_path / "novo.mp4", tmp_path / "sub" / "velho.mp4", tmp_path / "nota.txt"
    velho.parent.mkdir()
    for p in (novo, velho, outro):
        p.write_bytes(b"x")
    # Muda a data do vídeo "velho" para 10 dias atrás.
    dez_dias = time.time() - 10 * 86400
    os.utime(velho, (dez_dias, dez_dias))
    achados = videos.listar_gravacoes(tmp_path, dias=7)
    assert [g.caminho.name for g in achados] == ["novo.mp4"]


def test_extrair_frames_intervalo(tmp_path, criar_video):
    """Vídeo de 4 segundos com intervalo de 2s gera frames nos segundos 0 e 2."""
    v = criar_video(tmp_path / "a.mp4", (0, 0, 255), segundos=4, fps=10)
    frames = list(videos.extrair_frames(v, intervalo_s=2))
    assert [round(t) for t, _ in frames] == [0, 2]


def test_extrair_frames_video_invalido(tmp_path):
    """Arquivo que não é vídeo de verdade dá erro claro."""
    ruim = tmp_path / "ruim.mp4"
    ruim.write_bytes(b"nao e video")
    with pytest.raises(OSError):
        list(videos.extrair_frames(ruim))


def test_classificador_e_confianca_minima(pasta_modelo):
    """O modelo responde uma classe; com exigência impossível (101%), responde INDEFINIDO."""
    vermelho = Image.new("RGB", (64, 48), (255, 0, 0))
    clf = Classificador(pasta_modelo / "classificador.onnx", pasta_modelo / "classes.json")
    assert clf.prever(vermelho).classe in {"HDPE", "PET", "PP"}
    rigido = Classificador(pasta_modelo / "classificador.onnx", pasta_modelo / "classes.json", 1.01)
    assert rigido.prever(vermelho).classe == config.CLASSE_INDEFINIDA


def test_fluxo_completo(tmp_path, pasta_modelo, criar_video):
    """Roda o programa inteiro: um vídeo bom e um quebrado."""
    gravacoes = tmp_path / "gravacoes"
    gravacoes.mkdir()
    criar_video(gravacoes / "a.mp4", (0, 0, 255))
    (gravacoes / "quebrado.mp4").write_bytes(b"lixo")
    saida = tmp_path / "out"
    codigo = analisar.main(["--pasta", str(gravacoes), "--modelo", str(pasta_modelo),
                            "--saida", str(saida), "--intervalo", "1"])
    assert codigo == 0
    # Vídeo de 3s com 1 frame por segundo = 3 linhas no CSV.
    linhas = list(csv.DictReader((saida / "frames.csv").open(encoding="utf-8-sig")))
    assert len(linhas) == 3 and {r["video"] for r in linhas} == {"a.mp4"}
    html = (saida / "relatorio.html").read_text(encoding="utf-8")
    assert "quebrado.mp4" in html  # vídeo ruim reportado, sem derrubar o resto


def test_pasta_inexistente(tmp_path, pasta_modelo):
    """Pasta que não existe: programa avisa e sai com código de erro 2."""
    assert analisar.main(["--pasta", str(tmp_path / "nao_existe"), "--modelo", str(pasta_modelo)]) == 2


def test_sem_videos_recentes(tmp_path, pasta_modelo):
    """Pasta sem vídeos: programa termina sem erro."""
    assert analisar.main(["--pasta", str(tmp_path), "--modelo", str(pasta_modelo)]) == 0
