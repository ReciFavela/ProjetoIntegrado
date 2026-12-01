"""Permite rodar o programa com: python -m recifavela --pasta <pasta>"""
import sys

from .analisar import main

# Roda o programa e devolve o código de saída (0 = deu certo) para o sistema.
sys.exit(main())
