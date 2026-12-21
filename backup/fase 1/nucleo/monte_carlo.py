"""Simulação de Monte Carlo (capítulos 7.3 e 7.4).

.. math::
   \\hat p_f = \\frac{n_f}{N}, \\qquad
   CV(\\hat p_f) = \\sqrt{\\frac{1 - \\hat p_f}{N\\,\\hat p_f}}, \\qquad
   N_{\\text{necessário}} = \\frac{1 - p_f}{CV_{\\text{alvo}}^2\\, p_f}

O intervalo de confiança da :math:`p_f` é o exato de Clopper-Pearson (binomial),
válido inclusive quando não há falhas. O índice de confiabilidade equivalente é
:math:`\\beta = -\\Phi^{-1}(\\hat p_f)`.

Referências: Ang & Tang (2007), cap. 8; Melchers & Beck (2018), cap. 3;
Clopper, C. J.; Pearson, E. S. *Biometrika*, 26(4), 404-413, 1934.
"""
from __future__ import annotations

import time

import numpy as np
from scipy import stats

from .amostragem import normais_padrao
from .problema import Problema, ResultadoMetodo


def intervalo_clopper_pearson(n_falhas: int, n: int, confianca: float = 0.95):
    """Intervalo de confiança exato (Clopper-Pearson) para a :math:`p_f`."""
    a = 1 - confianca
    lo = 0.0 if n_falhas == 0 else stats.beta.ppf(a / 2, n_falhas, n - n_falhas + 1)
    hi = 1.0 if n_falhas == n else stats.beta.ppf(1 - a / 2, n_falhas + 1, n - n_falhas)
    return float(lo), float(hi)


def beta_de_pf(pf: float) -> float:
    """Índice de confiabilidade equivalente :math:`\\beta = -\\Phi^{-1}(p_f)`."""
    return float(-stats.norm.ppf(pf)) if 0 < pf < 1 else (np.inf if pf == 0 else -np.inf)


def n_necessario(pf: float, cv_alvo: float = 0.10) -> int:
    """Número de simulações para estimar ``pf`` com o CV desejado."""
    return int(np.ceil((1 - pf) / (cv_alvo ** 2 * pf)))


def monte_carlo(problema: Problema, n: int = 100_000, rng=None, lote: int = 100_000,
                cv_alvo: float | None = None, n_max: int = 10_000_000,
                metodo_amostragem: str = "mc", confianca: float = 0.95,
                guardar_g: bool = False, pontos_convergencia: int = 200) -> ResultadoMetodo:
    """Estima a probabilidade de falha por simulação de Monte Carlo.

    Parâmetros
    ----------
    problema : Problema
    n : int
        Número de simulações (mínimo, se ``cv_alvo`` for dado).
    rng : int ou numpy.random.Generator, opcional
        Semente para resultados reprodutíveis.
    lote : int
        Simulações por lote (controla a memória).
    cv_alvo : float, opcional
        Se dado, continua simulando em lotes até :math:`CV(\\hat p_f) \\le` ``cv_alvo``
        ou até ``n_max``.
    metodo_amostragem : {'mc', 'lhs'}
    confianca : float
        Nível do intervalo de confiança da :math:`p_f`.
    guardar_g : bool
        Guarda os valores de ``g`` (para histograma); cuidado com a memória.

    Retorna
    -------
    ResultadoMetodo
        ``detalhes``: ``n_falhas``, ``cv_pf``, ``ic`` (intervalo de confiança),
        ``media_g``, ``desvio_g``, ``convergencia`` (dicionário com ``n``,
        ``pf`` e ``cv`` acumulados), ``n_necessario_cv10`` e, se pedido, ``g``.
    """
    t0 = time.perf_counter()
    rng = np.random.default_rng(rng)
    ev0 = problema.g.n_avaliacoes
    alvo_total = max(int(n), 1)
    checkpoints = np.unique(np.geomspace(10, max(alvo_total, 11), pontos_convergencia).astype(int))
    hist_n, hist_pf = [], []
    soma_g = soma_g2 = 0.0
    n_feito = n_f = 0
    gs = []
    while True:
        m = min(lote, alvo_total - n_feito)
        if m <= 0:
            if cv_alvo is None or n_feito >= n_max:
                break
            pf_atual = n_f / n_feito
            if n_f > 0 and np.sqrt((1 - pf_atual) / (n_feito * pf_atual)) <= cv_alvo:
                break
            alvo_total = min(n_max, alvo_total + max(lote, n_feito))
            checkpoints = np.unique(np.concatenate(
                [checkpoints, np.geomspace(n_feito + 1, alvo_total, 50).astype(int)]))
            continue
        U = normais_padrao(m, problema.d, rng, metodo_amostragem)
        g = problema.G_u(U)
        falha = g < 0
        cum = n_f + np.cumsum(falha)
        sel = checkpoints[(checkpoints > n_feito) & (checkpoints <= n_feito + m)]
        for c in sel:
            hist_n.append(int(c))
            hist_pf.append(cum[c - n_feito - 1] / c)
        n_f = int(cum[-1])
        n_feito += m
        soma_g += float(np.sum(g))
        soma_g2 += float(np.sum(g * g))
        if guardar_g:
            gs.append(g + problema.limite)
    pf = n_f / n_feito
    cv = float(np.sqrt((1 - pf) / (n_feito * pf))) if n_f > 0 else np.inf
    hist_n = np.array(hist_n)
    hist_pf = np.array(hist_pf)
    with np.errstate(divide="ignore", invalid="ignore"):
        hist_cv = np.where(hist_pf > 0, np.sqrt((1 - hist_pf) / (hist_n * hist_pf)), np.inf)
    media_g = soma_g / n_feito
    desvio_g = float(np.sqrt(max(soma_g2 / n_feito - media_g ** 2, 0.0) * n_feito / max(n_feito - 1, 1)))
    det = {
        "n_simulacoes": n_feito, "n_falhas": n_f, "cv_pf": cv,
        "ic": intervalo_clopper_pearson(n_f, n_feito, confianca), "confianca": confianca,
        "media_g": media_g + problema.limite, "desvio_g": desvio_g,
        "convergencia": {"n": hist_n, "pf": hist_pf, "cv": hist_cv},
        "n_necessario_cv10": n_necessario(pf) if n_f > 0 else None,
        "amostragem": metodo_amostragem,
    }
    if guardar_g:
        det["g"] = np.concatenate(gs)
    if n_f == 0:
        det["aviso"] = ("Nenhuma falha simulada: pf < limite superior do IC. "
                        "Aumente n ou use amostragem por importância.")
    return ResultadoMetodo("Monte Carlo", beta_de_pf(pf), pf, time.perf_counter() - t0,
                           problema.g.n_avaliacoes - ev0, det)
