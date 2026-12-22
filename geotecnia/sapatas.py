r"""Capacidade de carga de sapatas: Terzaghi, Meyerhof, Vesić e o modelo do curso (Fases 4 e 6).

.. math::
   q_u = c' N_c s_c d_c + q_0 N_q s_q d_q + \tfrac12 \gamma_2 B N_\gamma s_\gamma d_\gamma

Carga vertical e centrada, base e terreno horizontais, tensões efetivas. Todas as funções aceitam
vetores e devolvem os valores intermediários, para a memória de cálculo.

* **Terzaghi (1943)**: Nq e Nc originais; :math:`N_\gamma` pela aproximação de Coduto (2001), porque o
  original é uma tabela. Na sapata retangular, os fatores de forma 1 + 0,3 B/L e 1 − 0,2 B/L ligam os
  valores de sapata corrida e quadrada.
* **Meyerhof (1963)**: fatores de forma e de profundidade próprios.
* **Vesić (1973)**: forma de De Beer e profundidade de Hansen, com arco tangente quando D > B.
* **Curso (Brinch Hansen)**: sapata corrida sem fatores de forma, usada nos capítulos 4 a 7 de Zhang.
"""
from __future__ import annotations

import numpy as np

METODOS_SAPATA = ("Vesić", "Terzaghi", "Meyerhof", "Curso (Brinch Hansen)")
RUPTURAS = ("geral", "local")
GAMA_W = 9.81
PHI_MIN = 0.01  # graus; evita 0/0 em Nc e leva ao limite de φ = 0


def sobrecarga_e_peso(D, B, zw, gama, gama_sat):
    """Tensão efetiva na cota da base (kPa) e peso específico efetivo abaixo dela (kN/m³).

    ``zw`` é a profundidade do nível d'água. Entre a base e a profundidade D + B, o peso
    específico varia linearmente entre o submerso e o natural.
    """
    sub = gama_sat - GAMA_W
    seco = np.clip(zw, 0, D)
    q0 = gama * seco + sub * (D - seco)
    return q0, sub + np.clip((zw - D) / B, 0, 1) * (gama - sub)


def tensao_ruptura(c, phi, q0, gama2, B, L, D, metodo="Vesić", ruptura="geral") -> dict:
    """Tensão de ruptura ``qu`` (kPa) e os fatores usados. ``phi`` em graus."""
    if metodo not in METODOS_SAPATA:
        raise ValueError(f"Método desconhecido: {metodo!r}. Use um de {METODOS_SAPATA}.")
    if ruptura not in RUPTURAS:
        raise ValueError(f"Ruptura deve ser uma de {RUPTURAS}.")
    tan = np.tan(np.radians(np.maximum(phi, PHI_MIN)))
    if ruptura == "local":  # Terzaghi: dois terços de c e de tan φ
        c, tan = 2 / 3 * np.asarray(c, float), 2 / 3 * tan
    f = np.arctan(tan)
    r = B / L
    Nq = np.exp(np.pi * tan) * np.tan(np.pi / 4 + f / 2) ** 2
    um = 1.0
    sc = sq = sg = dc = dq = dg = um
    if metodo == "Terzaghi":
        Nq = np.exp(2 * (0.75 * np.pi - f / 2) * tan) / (2 * np.cos(np.pi / 4 + f / 2) ** 2)
        Ng = 2 * (Nq + 1) * tan / (1 + 0.4 * np.sin(4 * f))
        sc, sg = 1 + 0.3 * r, 1 - 0.2 * r
    elif metodo == "Meyerhof":
        Kp = np.tan(np.pi / 4 + f / 2) ** 2
        Ng = (Nq - 1) * np.tan(1.4 * f)
        atrito = np.degrees(f) > 10
        sc, dc = 1 + 0.2 * Kp * r, 1 + 0.2 * np.sqrt(Kp) * D / B
        sq = sg = np.where(atrito, 1 + 0.1 * Kp * r, 1.0)
        dq = dg = np.where(atrito, 1 + 0.1 * np.sqrt(Kp) * D / B, 1.0)
    elif metodo == "Vesić":
        Ng = 2 * (Nq + 1) * tan
    else:
        Ng = 1.8 * (Nq - 1) * tan
    Nc = (Nq - 1) / tan
    if metodo == "Vesić":
        k = np.where(np.asarray(D) <= B, D / B, np.arctan(D / B))
        sc, sq, sg = 1 + Nq / Nc * r, 1 + r * tan, np.maximum(1 - 0.4 * r, 0.6)
        dq = 1 + 2 * tan * (1 - np.sin(f)) ** 2 * k
        dc = dq + (dq - 1) / (Nc * tan)
    pc, pq, pg = c * Nc * sc * dc, q0 * Nq * sq * dq, 0.5 * gama2 * B * Ng * sg * dg
    return {"c": c, "phi": np.degrees(f), "Nc": Nc, "Nq": Nq, "Ng": Ng, "sc": sc, "sq": sq, "sg": sg,
            "dc": dc, "dq": dq, "dg": dg, "pc": pc, "pq": pq, "pg": pg, "qu": pc + pq + pg}


def fs_sapata(c, phi, gama, gama_sat, zw, B, L, D, G, Q, metodo="Vesić", ruptura="geral") -> dict:
    r"""Fator de segurança :math:`FS = q_u / q`, com :math:`q = (G + Q)/(B L)`."""
    q0, g2 = sobrecarga_e_peso(D, B, zw, gama, gama_sat)
    d = tensao_ruptura(c, phi, q0, g2, B, L, D, metodo, ruptura)
    q = (G + Q) / (B * L)
    return {**d, "q0": q0, "g2": g2, "q": q, "FS": d["qu"] / q}
