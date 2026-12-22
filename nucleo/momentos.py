"""Métodos baseados em momentos (capítulo 4): FOSM e estimativas pontuais de Rosenblueth (PEM).

**FOSM** (*first-order second-moment*, método de primeira ordem pela média):
expansão de Taylor de primeira ordem em torno da média,

.. math::
   \\mu_g \\approx g(\\boldsymbol{\\mu}), \\qquad
   \\sigma_g^2 \\approx \\nabla g^T\\, \\mathbf{C}\\, \\nabla g, \\qquad
   \\beta = \\frac{\\mu_g}{\\sigma_g}

com derivadas por diferenças finitas centrais. Só usa médias, desvios e
correlações: duas variáveis com os mesmos momentos e distribuições diferentes
dão o mesmo β.

**PEM** (*point estimate method*, Rosenblueth, 1975): avalia ``g`` nos
:math:`2^n` pontos :math:`\\mu_i \\pm \\sigma_i`, com pesos

.. math::
   P_{s_1 \\dots s_n} = \\frac{1}{2^n}\\left(1 + \\sum_{i<j} s_i s_j \\rho_{ij}\\right),
   \\qquad E[g^m] \\approx \\sum P\\, g^m

Bom quando cada avaliação é cara (Slide, Plaxis) e há poucas variáveis.

Referências: Rosenblueth, E. Point estimates for probability moments. *PNAS*,
72(10), 3812-3814, 1975. Baecher & Christian (2003), cap. 14. U.S. Army Corps
of Engineers. *ETL 1110-2-556*, 1999.
"""
from __future__ import annotations

import itertools
import time
import warnings

import numpy as np
from scipy import stats

from .problema import Problema, ResultadoMetodo


def _beta_lognormal(mu, sigma, limite):
    """β supondo g lognormal (usual para fator de segurança, falha em g < limite > 0)."""
    if mu <= 0 or limite <= 0:
        return None
    V2 = (sigma / mu) ** 2
    return float(np.log(mu / np.sqrt(1 + V2) / limite) / np.sqrt(np.log1p(V2)))


def fosm(problema: Problema, passo: float = 1e-4) -> ResultadoMetodo:
    """Índice de confiabilidade pelo método de primeira ordem pela média (FOSM).

    Parâmetros
    ----------
    problema : Problema
    passo : float
        Passo relativo das diferenças finitas: :math:`h_i = \\text{passo}\\cdot\\sigma_i`.

    Retorna
    -------
    ResultadoMetodo
        ``detalhes``: ``media_g``, ``desvio_g``, ``gradiente``, ``contribuicao``
        (parcela de cada variável na variância de g), ``beta_lognormal``
        (quando ``limite > 0``, para g do tipo FS).
    """
    t0 = time.perf_counter()
    ev0 = problema.g.n_avaliacoes
    nat = problema.nataf
    mu, sd, d = nat.medias, nat.desvios, problema.d
    P = np.repeat(mu[None, :], 2 * d + 1, axis=0)
    for i in range(d):
        P[1 + 2 * i, i] += passo * sd[i]
        P[2 + 2 * i, i] -= passo * sd[i]
    g = problema.g(P)
    grad = (g[1::2] - g[2::2]) / (2 * passo * sd)
    C = nat.covariancia
    Cg = C @ grad
    var = float(grad @ Cg)
    sg = np.sqrt(var)
    mg = float(g[0])
    beta = float(mg / sg)
    det = {"media_g": mg + problema.limite, "desvio_g": float(sg),
           "gradiente": {k: float(v) for k, v in zip(problema.nomes, grad)},
           "contribuicao": {k: float(v) for k, v in zip(problema.nomes, grad * Cg / var)}}
    if problema.limite > 0:
        det["beta_lognormal"] = _beta_lognormal(mg + problema.limite, sg, problema.limite)
    return ResultadoMetodo("FOSM", beta, float(stats.norm.cdf(-beta)),
                           time.perf_counter() - t0, problema.g.n_avaliacoes - ev0, det)


def pem(problema: Problema) -> ResultadoMetodo:
    """Índice de confiabilidade pelo método das estimativas pontuais de Rosenblueth (PEM).

    Retorna
    -------
    ResultadoMetodo
        ``detalhes``: ``media_g``, ``desvio_g``, ``assimetria_g``, ``pontos``
        (matriz 2ⁿ × n), ``pesos``, ``valores_g`` e ``beta_lognormal``
        (quando ``limite > 0``).
    """
    t0 = time.perf_counter()
    ev0 = problema.g.n_avaliacoes
    nat = problema.nataf
    d = problema.d
    if d > 12:
        warnings.warn(f"PEM com {d} variáveis exige {2 ** d} avaliações de g.")
    S = np.array(list(itertools.product([1.0, -1.0], repeat=d)))
    R = nat.R
    iu = np.triu_indices(d, 1)
    pesos = (1 + np.sum(S[:, iu[0]] * S[:, iu[1]] * R[iu], axis=1)) / 2 ** d
    if np.any(pesos < 0):
        warnings.warn("Há pesos negativos no PEM (correlações fortes); use com cautela.")
    X = nat.medias + S * nat.desvios
    g = problema.g(X)
    m1 = float(pesos @ g)
    m2 = float(pesos @ (g - m1) ** 2)
    m3 = float(pesos @ (g - m1) ** 3)
    sg = np.sqrt(m2)
    beta = float(m1 / sg)
    det = {"media_g": m1 + problema.limite, "desvio_g": float(sg),
           "assimetria_g": m3 / sg ** 3 if sg > 0 else 0.0,
           "pontos": X, "pesos": pesos, "valores_g": g + problema.limite}
    if problema.limite > 0:
        det["beta_lognormal"] = _beta_lognormal(m1 + problema.limite, sg, problema.limite)
    return ResultadoMetodo("PEM (Rosenblueth)", beta, float(stats.norm.cdf(-beta)),
                           time.perf_counter() - t0, problema.g.n_avaliacoes - ev0, det)
