"""Ajuste de distribuições a dados de ensaio.

Para cada distribuição candidata, os parâmetros são estimados por máxima
verossimilhança (MLE, *maximum likelihood estimation*) e a aderência é medida por:

* teste de Kolmogorov-Smirnov (KS): :math:`D_n = \\max_x |F_n(x) - F(x)|`;
* teste de Anderson-Darling (AD), que dá mais peso às caudas:

.. math::
   A^2 = -n - \\frac{1}{n}\\sum_{i=1}^{n} (2i-1)\\left[\\ln F(x_{(i)}) + \\ln\\left(1 - F(x_{(n+1-i)})\\right)\\right]

* critério de informação de Akaike (AIC): :math:`AIC = 2k - 2\\ln L`.

Atenção: os valores-p "nominais" dos testes supõem parâmetros conhecidos; como
eles foram estimados dos mesmos dados, ficam otimistas. Use ``bootstrap > 0``
para valores-p corrigidos por *bootstrap* paramétrico (procedimento do tipo
Lilliefors).

Referências: Ang & Tang (2007), cap. 7; D'Agostino, R. B.; Stephens, M. A.
*Goodness-of-Fit Techniques*, Marcel Dekker, 1986.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import warnings

import numpy as np
from scipy import stats

from .distribuicoes import Variavel

_SCIPY = {
    "normal": stats.norm, "lognormal": stats.lognorm, "uniforme": stats.uniform,
    "triangular": stats.triang, "gama": stats.gamma, "weibull": stats.weibull_min,
    "gumbel": stats.gumbel_r, "beta": stats.beta,
}
_FIXAR_ZERO = {"lognormal", "gama", "weibull"}  # 2 parâmetros, origem em zero


@dataclass
class ResultadoAjuste:
    """Resultado do ajuste de uma distribuição.

    Atributos
    ---------
    tipo : str
    variavel : Variavel
        Variável pronta para usar em :func:`nucleo.analisar`.
    ks, ks_p : float
        Estatística e valor-p de Kolmogorov-Smirnov (KS).
    ad, ad_p : float
        Estatística :math:`A^2` de Anderson-Darling (AD) e seu valor-p
        (``None`` sem *bootstrap*).
    aic : float
        Critério de informação de Akaike (AIC); menor é melhor.
    """
    tipo: str
    variavel: Variavel
    ks: float
    ks_p: float
    ad: float
    ad_p: float | None
    aic: float
    log_verossimilhanca: float
    n_parametros: int
    detalhes: dict = field(default_factory=dict)

    def __repr__(self):
        adp = "-" if self.ad_p is None else f"{self.ad_p:.3f}"
        return (f"ResultadoAjuste({self.tipo}: media={self.variavel.media:.4g}, "
                f"cv={self.variavel.cv:.3g}, KS={self.ks:.4f} (p={self.ks_p:.3f}), "
                f"AD={self.ad:.3f} (p={adp}), AIC={self.aic:.1f})")


def estatistica_ad(dados, cdf) -> float:
    """Estatística :math:`A^2` de Anderson-Darling (AD) para a CDF ``cdf``."""
    x = np.sort(np.asarray(dados, float))
    n = x.size
    F = np.clip(cdf(x), 1e-300, 1 - 1e-16)
    i = np.arange(1, n + 1)
    return float(-n - np.mean((2 * i - 1) * (np.log(F) + np.log1p(-F[::-1]))))


def _ajustar_um(tipo, x):
    fam = _SCIPY[tipo]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if tipo in _FIXAR_ZERO:
            if np.any(x <= 0):
                raise ValueError("dados não positivos")
            params = fam.fit(x, floc=0)
            k = len(params) - 1
        else:
            params = fam.fit(x)
            k = len(params)
    dist = fam(*params)
    logL = float(np.sum(dist.logpdf(x)))
    if not np.isfinite(logL):
        raise ValueError("verossimilhança infinita")
    return dist, params, k, logL


def ajustar(dados, tipos=None, bootstrap: int = 0, semente=None,
            criterio: str = "ad") -> list[ResultadoAjuste]:
    """Ajusta distribuições aos dados e ordena da melhor para a pior.

    Parâmetros
    ----------
    dados : array-like
        Amostra (ex.: valores de c' de vários ensaios). Mínimo de 5 valores.
    tipos : lista de str, opcional
        Distribuições candidatas. Padrão: todas as oito.
    bootstrap : int
        Número de réplicas do *bootstrap* paramétrico para corrigir os
        valores-p de KS e AD. 0 (padrão) não corrige.
    semente : int, opcional
        Semente do gerador aleatório do *bootstrap*.
    criterio : {'ad', 'ks', 'aic'}
        Critério de ordenação.

    Retorna
    -------
    list[ResultadoAjuste]
        Do melhor para o pior. Distribuições que não puderam ser ajustadas
        (ex.: lognormal com dados negativos) são omitidas.

    Exemplos
    --------
    >>> import numpy as np
    >>> x = Variavel('lognormal', media=20, cv=0.3).amostrar(500, rng=1)
    >>> ajustar(x, tipos=['normal', 'lognormal'])[0].tipo
    'lognormal'
    """
    x = np.asarray(dados, float)
    x = x[np.isfinite(x)]
    if x.size < 5:
        raise ValueError("São necessários pelo menos 5 dados.")
    tipos = list(_SCIPY) if tipos is None else [t.lower() for t in tipos]
    rng = np.random.default_rng(semente)
    resultados = []
    for tipo in tipos:
        try:
            dist, params, k, logL = _ajustar_um(tipo, x)
        except Exception:
            continue
        ks, ks_p = stats.kstest(x, dist.cdf)
        ad = estatistica_ad(x, dist.cdf)
        ad_p = None
        if bootstrap > 0:
            ks_b, ad_b = [], []
            for _ in range(bootstrap):
                xb = dist.rvs(size=x.size, random_state=rng)
                try:
                    db, *_ = _ajustar_um(tipo, xb)
                except Exception:
                    continue
                ks_b.append(stats.kstest(xb, db.cdf).statistic)
                ad_b.append(estatistica_ad(xb, db.cdf))
            if ks_b:
                ks_p = float((1 + np.sum(np.array(ks_b) >= ks)) / (1 + len(ks_b)))
                ad_p = float((1 + np.sum(np.array(ad_b) >= ad)) / (1 + len(ad_b)))
        var = Variavel.de_scipy(tipo, dist)
        resultados.append(ResultadoAjuste(
            tipo=tipo, variavel=var, ks=float(ks), ks_p=float(ks_p), ad=ad,
            ad_p=ad_p, aic=2 * k - 2 * logL, log_verossimilhanca=logL,
            n_parametros=k, detalhes={"params_scipy": params}))
    chave = {"ad": lambda r: r.ad, "ks": lambda r: r.ks, "aic": lambda r: r.aic}[criterio]
    return sorted(resultados, key=chave)


def tabela_ajuste(resultados: list[ResultadoAjuste]) -> str:
    """Tabela de texto com média, CV, KS, AD e AIC de cada ajuste."""
    linhas = [f"{'Distribuição':<12} {'média':>10} {'CV':>7} {'KS':>7} {'p(KS)':>7} "
              f"{'AD':>7} {'p(AD)':>7} {'AIC':>9}"]
    for r in resultados:
        adp = "-" if r.ad_p is None else f"{r.ad_p:.3f}"
        linhas.append(f"{r.tipo:<12} {r.variavel.media:>10.4g} {r.variavel.cv:>7.3f} "
                      f"{r.ks:>7.4f} {r.ks_p:>7.3f} {r.ad:>7.3f} {adp:>7} {r.aic:>9.1f}")
    return "\n".join(linhas)
