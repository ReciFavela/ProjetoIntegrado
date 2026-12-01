"""Ponto de entrada do executável (PyInstaller).

O PyInstaller precisa de um arquivo .py "solto" para começar o .exe.
Ele só chama a mesma função principal usada no terminal.
"""
import sys

from recifavela.analisar import main

if __name__ == "__main__":
    sys.exit(main())
