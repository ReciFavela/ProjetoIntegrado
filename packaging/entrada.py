"""Ponto de entrada do executável (PyInstaller)."""
import sys

from recifavela.analisar import main

if __name__ == "__main__":
    sys.exit(main())
