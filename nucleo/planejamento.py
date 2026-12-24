r"""Planejamento de experimentos para a superfície de resposta (Fase 10).

Os pontos saem em unidades codificadas: 0 é o centro e 1 é um passo em cada variável.

* **Planejamento composto central (CCD, central composite design)**: vértices de um cubo (±1), pontos axiais
  a uma distância :math:`\alpha` do centro e o ponto central. Com :math:`\alpha = F^{1/4}`, sendo F o número
  de vértices, o erro de previsão depende só da distância ao centro (planejamento rotacional). Para quatro
  variáveis: 16 + 8 + 1 = 25 pontos e α = 2. Com 5 ou mais variáveis usa-se metade dos vértices, o que ainda
  permite estimar todos os produtos de duas variáveis.
* **Estrela (2n + 1)**: só o centro e os pontos axiais, como no capítulo 6 do curso. Não estima produtos.

Referências: Box, G. E. P.; Wilson, K. B. On the experimental attainment of optimum conditions. *JRSS B*,
13(1), 1-45, 1951. Myers, R. H.; Montgomery, D. C.; Anderson-Cook, C. M. *Response Surface Methodology*,
4ª ed., Wiley, 2016.
"""
from __future__ import annotations

import itertools

import numpy as np

PLANOS = ("composto_central", "estrela")


def composto_central(d: int, alfa: float | None = None, fracionado: bool | None = None) -> np.ndarray:
    """Pontos do planejamento composto central, com o ponto central na primeira linha.

    >>> composto_central(4).shape
    (25, 4)
    >>> float(composto_central(4).max())
    2.0
    """
    if d < 1:
        raise ValueError("O planejamento precisa de ao menos uma variável.")
    if fracionado is None:
        fracionado = d >= 5
    if fracionado and d < 5:
        raise ValueError("Metade dos vértices só permite estimar todos os produtos com 5 ou mais variáveis.")
    if fracionado:
        base = np.array(list(itertools.product((-1.0, 1.0), repeat=d - 1)))
        cubo = np.column_stack([base, base.prod(axis=1)])
    else:
        cubo = np.array(list(itertools.product((-1.0, 1.0), repeat=d)))
    a = len(cubo) ** 0.25 if alfa is None else float(alfa)
    if a <= 0:
        raise ValueError("A distância axial deve ser positiva.")
    return np.vstack([np.zeros((1, d)), cubo, estrela(d, a)[1:]])


def estrela(d: int, m: float = 1.0) -> np.ndarray:
    """Centro e pontos axiais a uma distância ``m``: 2n + 1 pontos (curso, seção 6.2)."""
    eixos = np.zeros((2 * d, d))
    for i in range(d):
        eixos[2 * i, i], eixos[2 * i + 1, i] = -m, m
    return np.vstack([np.zeros((1, d)), eixos])


def planejar(plano: str, d: int, alfa: float | None = None) -> np.ndarray:
    """Pontos codificados do plano pedido."""
    if plano == "composto_central":
        return composto_central(d, alfa)
    if plano == "estrela":
        return estrela(d, 1.0 if alfa is None else alfa)
    raise ValueError(f"Plano desconhecido: {plano!r}. Use um de {PLANOS}.")
