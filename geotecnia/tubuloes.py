r"""Capacidade de carga de tubulões (Fase 4).

* **N_SPT (Alonso, 1983)**: :math:`\sigma_{adm} = N/30` em MPa, com N médio no bulbo da base limitado a 18.
  O fator de segurança (FS) embutido é tratado como 3, o mínimo da NBR 6122 para método semiempírico em base
  apoiada no solo. A tensão de ruptura fica :math:`\sigma_r = 3 N/30 = 100 N` (kPa). É hipótese deste projeto.
  Valores de N abaixo de 6 não são elevados a 6, como no método original, por segurança.
* **Teórico (Vesić)**: a fórmula de sapatas, com a base circular tratada como quadrada de lado Db.

O atrito do fuste e o peso próprio podem ser desprezados juntos, prática comum, ou considerados juntos.
"""
from __future__ import annotations

import numpy as np

from .sapatas import sobrecarga_e_peso, tensao_ruptura

METODOS_TUBULAO = ("N_SPT (Alonso)", "Teórico (Vesić)")
FUSTE = ("desprezar atrito e peso próprio", "considerar atrito e peso próprio")
GAMA_CONCRETO = 25.0


def fs_tubulao(Db, H, G, Q, N=None, c=None, phi=None, gama=None, gama_sat=None, zw=None, Df=0.0, fs=0.0, Lf=0.0,
               metodo=METODOS_TUBULAO[0], fuste=FUSTE[0]) -> dict:
    """Fator de segurança (FS) da base alargada, com ou sem o fuste. Unidades: m, kN e kPa."""
    Ab = np.pi / 4 * Db ** 2
    if metodo == METODOS_TUBULAO[0]:
        Nl = np.minimum(N, 18)
        d = {"Nl": Nl, "sr": 100.0 * Nl}
    elif metodo == METODOS_TUBULAO[1]:
        q0, g2 = sobrecarga_e_peso(H, Db, zw, gama, gama_sat)
        d = tensao_ruptura(c, phi, q0, g2, Db, Db, H, "Vesić")
        d.update(q0=q0, g2=g2, sr=d["qu"])
    else:
        raise ValueError(f"Método desconhecido: {metodo!r}. Use um de {METODOS_TUBULAO}.")
    com = fuste == FUSTE[1]
    Rl = np.pi * Df * Lf * fs if com else 0.0
    W = GAMA_CONCRETO * np.pi / 4 * Df ** 2 * H if com else 0.0
    Rb = d["sr"] * Ab
    S = G + Q + W
    return {**d, "Ab": Ab, "Rb": Rb, "Rl": Rl, "W": W, "S": S, "FS": (Rb + Rl) / S}
