# -*- mode: python ; coding: utf-8 -*-
# Build:  pyinstaller packaging/recifavela.spec --noconfirm
# Requer modelos/classificador.onnx e modelos/classes.json (veja scripts/exportar_onnx.py).
from pathlib import Path

raiz = Path(SPECPATH).parent

a = Analysis(
    [str(raiz / "packaging" / "entrada.py")],
    pathex=[str(raiz)],
    datas=[(str(raiz / "modelos" / "classificador.onnx"), "modelos"),
           (str(raiz / "modelos" / "classes.json"), "modelos")],
    excludes=["torch", "torchvision", "tkinter", "matplotlib", "pandas", "scipy", "sklearn"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, [],
          name="recifavela-analisar", console=True, upx=False)
