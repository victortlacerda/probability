"""Gera os cinco artigos em PDF, Word e HTML. Uso: python -m artigos.obras_simuladas.gerar [nomes]."""
from __future__ import annotations

import importlib
import sys
import time
from pathlib import Path

from relatorio.documento import gerar

from . import calculos

OBRAS = {"sapatas": ("a1_sapatas", "artigo_1_sapatas"), "estacas": ("a2_estacas", "artigo_2_estacas"), "muro": ("a3_muro", "artigo_3_muro_de_arrimo"),
         "cortina": ("a4_cortina", "artigo_4_cortina_de_estacas"), "talude": ("a5_talude", "artigo_5_talude")}


def main(nomes=None, pasta=None, dados=None):
    pasta = Path(pasta or Path(__file__).parent / "saida")
    for n in nomes or OBRAS:
        ini = time.time()
        r = dados(n) if dados else getattr(calculos, n)()
        mod, arq = OBRAS[n]
        gerar(importlib.import_module(f".{mod}", __package__).montar(r), pasta, arq)
        print(f"{arq}: pronto em {time.time() - ini:.0f} s", flush=True)


if __name__ == "__main__":
    main([a for a in sys.argv[1:] if a in OBRAS])
