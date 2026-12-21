"""Confiabilidade de sistemas (capítulo 1).

* **Série**: o sistema falha se *qualquer* modo falhar, :math:`F = \\bigcup F_i`.
* **Paralelo**: o sistema falha só se *todos* falharem, :math:`F = \\bigcap F_i`.

Limites para o sistema em série:

.. math::
   \\max_i p_i \\le p_f \\le \\min\\left(1, \\textstyle\\sum p_i\\right) \\quad\\text{(Boole, qualquer dependência)}

.. math::
   \\max_i p_i \\le p_f \\le 1 - \\textstyle\\prod (1 - p_i) \\quad\\text{(Cornell, modos positivamente correlacionados)}

e os limites bimodais de Ditlevsen, com :math:`p_{ij} = P(F_i \\cap F_j)` e modos
em ordem decrescente de probabilidade:

.. math::
   p_1 + \\sum_{i=2}^{m}\\max\\left(0,\\; p_i - \\sum_{j<i} p_{ij}\\right) \\le p_f \\le
   \\sum_i p_i - \\sum_{i=2}^{m} \\max_{j<i} p_{ij}

Com modos linearizados pelo FORM, :math:`\\rho_{ij} = \\boldsymbol{\\alpha}_i^T\\boldsymbol{\\alpha}_j`
e :math:`p_{ij} = \\Phi_2(-\\beta_i, -\\beta_j; \\rho_{ij})`.

Para o sistema em paralelo: :math:`\\prod p_i \\le p_f \\le \\min p_i` (modos
positivamente correlacionados) e :math:`\\max(0, \\sum p_i - (m-1)) \\le p_f \\le \\min p_i`
(qualquer dependência).

Referências: Cornell, C. A. Bounds on the reliability of structural systems.
*J. Struct. Div. ASCE*, 93(1), 171-200, 1967. Ditlevsen, O. Narrow reliability
bounds for structural systems. *J. Struct. Mech.*, 7(4), 453-472, 1979.
Ang & Tang (2007), cap. 6.
"""
from __future__ import annotations

import numpy as np
from scipy import integrate, stats


def phi2(a: float, b: float, rho: float) -> float:
    """CDF normal bivariada padrão :math:`\\Phi_2(a, b; \\rho) = P(Z_1 \\le a, Z_2 \\le b)`.

    Integração unidimensional precisa também para probabilidades muito pequenas.
    """
    if rho >= 1 - 1e-12:
        return float(stats.norm.cdf(min(a, b)))
    if rho <= -1 + 1e-12:
        return float(max(0.0, stats.norm.cdf(a) - stats.norm.cdf(-b)))
    s = np.sqrt(1 - rho * rho)
    f = lambda x: stats.norm.pdf(x) * stats.norm.cdf((b - rho * x) / s)
    val, _ = integrate.quad(f, -np.inf, a, epsabs=0, epsrel=1e-10, limit=200)
    return float(val)


def correlacao_modos(resultados_form) -> np.ndarray:
    """Correlação entre modos de falha pelo FORM: :math:`\\rho_{ij} = \\boldsymbol{\\alpha}_i^T\\boldsymbol{\\alpha}_j`.

    Os modos devem usar as mesmas variáveis, na mesma ordem.
    """
    A = np.array([r.alfa_vetor for r in resultados_form])
    return A @ A.T


def _probs_conjuntas(betas, rho):
    m = len(betas)
    P = np.zeros((m, m))
    for i in range(m):
        for j in range(i + 1, m):
            P[i, j] = P[j, i] = phi2(-betas[i], -betas[j], rho[i, j])
    return P


def serie(pfs=None, betas=None, correlacao=None) -> dict:
    """Probabilidade de falha de um sistema em série e seus limites.

    Parâmetros
    ----------
    pfs : lista de float, opcional
        Probabilidades de falha dos modos.
    betas : lista de float, opcional
        Índices de confiabilidade dos modos (alternativa a ``pfs``).
    correlacao : array (m, m), opcional
        Correlação entre os modos (ex.: :func:`correlacao_modos`). Com ela,
        calcula os limites de Ditlevsen e a estimativa de primeira ordem
        :math:`1 - \\Phi_m(\\boldsymbol{\\beta}; \\mathbf{R})`.

    Retorna
    -------
    dict
        ``independentes``, ``boole``, ``cornell`` e, se houver correlação,
        ``ditlevsen`` e ``primeira_ordem``.
    """
    p, b = _normalizar(pfs, betas)
    out = {
        "independentes": float(1 - np.prod(1 - p)),
        "boole": (float(p.max()), float(min(1.0, p.sum()))),
        "cornell": (float(p.max()), float(1 - np.prod(1 - p))),
    }
    if correlacao is not None:
        R = np.asarray(correlacao, float)
        ordem = np.argsort(-p)
        ps, bs, Rs = p[ordem], b[ordem], R[np.ix_(ordem, ordem)]
        Pij = _probs_conjuntas(bs, Rs)
        inf = ps[0] + sum(max(0.0, ps[i] - Pij[i, :i].sum()) for i in range(1, len(ps)))
        sup = ps.sum() - sum(Pij[i, :i].max() for i in range(1, len(ps)))
        out["ditlevsen"] = (float(inf), float(min(1.0, sup)))
        out["prob_conjuntas"] = Pij
        out["primeira_ordem"] = float(1 - _mvn_cdf(b, R))
    return out


def paralelo(pfs=None, betas=None, correlacao=None) -> dict:
    """Probabilidade de falha de um sistema em paralelo e seus limites.

    Retorna
    -------
    dict
        ``independentes`` (:math:`\\prod p_i`), ``positivos`` (limites para modos
        positivamente correlacionados), ``qualquer`` (limites sem hipótese) e,
        com ``correlacao``, ``primeira_ordem`` = :math:`\\Phi_m(-\\boldsymbol{\\beta}; \\mathbf{R})`.
    """
    p, b = _normalizar(pfs, betas)
    out = {
        "independentes": float(np.prod(p)),
        "positivos": (float(np.prod(p)), float(p.min())),
        "qualquer": (float(max(0.0, p.sum() - (len(p) - 1))), float(p.min())),
    }
    if correlacao is not None:
        out["primeira_ordem"] = float(_mvn_cdf(-b, np.asarray(correlacao, float)))
    return out


def _normalizar(pfs, betas):
    if (pfs is None) == (betas is None):
        raise ValueError("Informe 'pfs' ou 'betas'.")
    if pfs is not None:
        p = np.asarray(pfs, float)
        b = -stats.norm.ppf(p)
    else:
        b = np.asarray(betas, float)
        p = stats.norm.cdf(-b)
    return p, b


def _mvn_cdf(lim, R):
    lim = np.asarray(lim, float)
    if len(lim) == 2:
        return phi2(lim[0], lim[1], R[0, 1])
    return float(stats.multivariate_normal(mean=np.zeros(len(lim)), cov=R,
                                           allow_singular=True).cdf(lim))


def g_serie(*funcoes):
    """Função de desempenho de um sistema em série: :math:`g = \\min_i g_i`.

    Cada ``g_i`` recebe argumentos nomeados; o resultado pode ser usado em
    :func:`nucleo.analisar` com Monte Carlo ou amostragem por importância.
    """
    def g(**kw):
        return np.minimum.reduce([np.asarray(f(**_filtrar(f, kw)), float) for f in funcoes])
    return g


def g_paralelo(*funcoes):
    """Função de desempenho de um sistema em paralelo: :math:`g = \\max_i g_i`."""
    def g(**kw):
        return np.maximum.reduce([np.asarray(f(**_filtrar(f, kw)), float) for f in funcoes])
    return g


def _filtrar(f, kw):
    import inspect
    try:
        ps = inspect.signature(f).parameters
    except (TypeError, ValueError):
        return kw
    if any(p.kind == p.VAR_KEYWORD for p in ps.values()):
        return kw
    return {k: v for k, v in kw.items() if k in ps}
