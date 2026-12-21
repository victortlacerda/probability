"""Amostragem por importância (capítulo 7.5).

As amostras são sorteadas de uma normal centrada no ponto de projeto
:math:`\\mathbf{u}^*` (obtido pelo FORM), onde as falhas são frequentes, e
corrigidas pelo peso :math:`w = \\varphi(\\mathbf{v}) / h(\\mathbf{v})`:

.. math::
   \\hat p_f = \\frac{1}{N}\\sum_{k=1}^{N} I[G(\\mathbf{v}_k) < 0]\\, w(\\mathbf{v}_k),
   \\qquad w(\\mathbf{v}) = \\exp\\left(-\\mathbf{v}^T\\mathbf{u}^* + \\tfrac12\\lVert\\mathbf{u}^*\\rVert^2\\right)

Para :math:`p_f \\le 10^{-4}` reduz o número de simulações em ordens de grandeza
em relação ao Monte Carlo simples, sem o erro de modelo do FORM.

Referências: Melchers & Beck (2018), cap. 3; Rubinstein, R. Y.; Kroese, D. P.
*Simulation and the Monte Carlo Method*, 3ª ed., Wiley, 2016.
"""
from __future__ import annotations

import time

import numpy as np

from .monte_carlo import beta_de_pf
from .problema import Problema, ResultadoMetodo


def amostragem_importancia(problema: Problema, n: int = 10_000, u_centro=None,
                           rng=None, lote: int = 100_000,
                           pontos_convergencia: int = 200) -> ResultadoMetodo:
    """Probabilidade de falha por amostragem por importância no espaço normal padrão.

    Parâmetros
    ----------
    problema : Problema
    n : int
        Número de simulações.
    u_centro : array, opcional
        Centro da densidade de amostragem. Padrão: ponto de projeto do FORM
        (executado aqui; suas avaliações entram na contagem).
    rng : int ou numpy.random.Generator, opcional

    Retorna
    -------
    ResultadoMetodo
        ``detalhes``: ``cv_pf``, ``ic`` (95 %, aproximação normal),
        ``u_centro``, ``convergencia``.
    """
    t0 = time.perf_counter()
    ev0 = problema.g.n_avaliacoes
    rng = np.random.default_rng(rng)
    if u_centro is None:
        from .form import form
        u_centro = form(problema).u_estrela
    c = np.asarray(u_centro, float)
    meio_c2 = 0.5 * c @ c
    soma = soma2 = 0.0
    feito = 0
    checkpoints = np.unique(np.geomspace(10, max(n, 11), pontos_convergencia).astype(int))
    hn, hpf, hcv = [], [], []
    while feito < n:
        m = min(lote, n - feito)
        V = rng.standard_normal((m, problema.d)) + c
        q = np.where(problema.G_u(V) < 0, np.exp(-V @ c + meio_c2), 0.0)
        cs, cs2 = soma + np.cumsum(q), soma2 + np.cumsum(q * q)
        for k in checkpoints[(checkpoints > feito) & (checkpoints <= feito + m)]:
            j = k - feito - 1
            p = cs[j] / k
            var = max(cs2[j] / k - p * p, 0.0) / k
            hn.append(int(k)); hpf.append(p); hcv.append(np.sqrt(var) / p if p > 0 else np.inf)
        soma, soma2 = float(cs[-1]), float(cs2[-1])
        feito += m
    pf = soma / feito
    var = max(soma2 / feito - pf * pf, 0.0) / feito
    dp = np.sqrt(var)
    det = {"n_simulacoes": feito, "cv_pf": dp / pf if pf > 0 else np.inf,
           "ic": (max(pf - 1.96 * dp, 0.0), pf + 1.96 * dp), "u_centro": c,
           "convergencia": {"n": np.array(hn), "pf": np.array(hpf), "cv": np.array(hcv)}}
    return ResultadoMetodo("Amostragem por importância", beta_de_pf(pf), pf,
                           time.perf_counter() - t0, problema.g.n_avaliacoes - ev0, det)
