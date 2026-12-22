"""Distribuições de probabilidade parametrizadas por média e coeficiente de variação (CV).

O engenheiro pensa em "média 1200 kN, CV 30 %", e não em ``s`` e ``scale`` do
SciPy. A classe :class:`Variavel` faz essa conversão para as oito distribuições
do curso (capítulos 2 e 3):

==============  ===========================================================
tipo            parâmetros internos obtidos de (média, desvio padrão)
==============  ===========================================================
``normal``      :math:`\\mu, \\sigma`
``lognormal``   :math:`\\zeta = \\sqrt{\\ln(1+V^2)}`, :math:`\\lambda = \\ln\\mu - \\zeta^2/2`
``uniforme``    :math:`a,b = \\mu \\mp \\sqrt{3}\\,\\sigma`
``triangular``  simétrica: :math:`a,b = \\mu \\mp \\sqrt{6}\\,\\sigma`; ou com ``moda``
``gama``        :math:`k = 1/V^2`, :math:`\\theta = \\mu V^2`
``weibull``     :math:`k` de :math:`V^2 = \\Gamma(1+2/k)/\\Gamma(1+1/k)^2 - 1`
``gumbel``      :math:`\\alpha = \\sigma\\sqrt{6}/\\pi`, :math:`u = \\mu - 0{,}5772\\,\\alpha` (máximos)
``beta``        no intervalo ``[a, b]`` (padrão [0, 1]) pelo método dos momentos
==============  ===========================================================

Referências: Ang, A. H-S.; Tang, W. H. *Probability Concepts in Engineering*,
2ª ed., Wiley, 2007, cap. 3. Baecher, G. B.; Christian, J. T. *Reliability and
Statistics in Geotechnical Engineering*, Wiley, 2003, cap. 3.
"""
from __future__ import annotations

import math

import numpy as np
from scipy import optimize, special, stats

EULER_GAMMA = 0.5772156649015329

TIPOS = ("normal", "lognormal", "uniforme", "triangular", "gama",
         "weibull", "gumbel", "beta")

_SINONIMOS = {
    "gaussiana": "normal", "log-normal": "lognormal", "lognorm": "lognormal",
    "uniform": "uniforme", "triangle": "triangular", "gamma": "gama",
    "weibull_min": "weibull", "gumbel_max": "gumbel", "ev1": "gumbel",
}


def _normalizar_tipo(tipo: str) -> str:
    t = tipo.strip().lower()
    t = _SINONIMOS.get(t, t)
    if t not in TIPOS:
        raise ValueError(f"Tipo de distribuição desconhecido: {tipo!r}. "
                         f"Use um de {TIPOS}.")
    return t


class Variavel:
    """Variável aleatória criada a partir da média e do coeficiente de variação (CV).

    Parâmetros
    ----------
    tipo : str
        Uma de ``normal``, ``lognormal``, ``uniforme``, ``triangular``, ``gama``,
        ``weibull``, ``gumbel`` ou ``beta``.
    media : float
        Média :math:`\\mu`.
    cv : float, opcional
        Coeficiente de variação :math:`V = \\sigma/\\mu`. Informe ``cv`` ou ``desvio``.
    desvio : float, opcional
        Desvio padrão :math:`\\sigma` (útil quando a média é zero ou negativa).
    moda : float, opcional
        Só para ``triangular``: moda (pico). Sem ela, a triangular é simétrica.
    minimo, maximo : float, opcional
        Só para ``beta``: limites do intervalo (padrão 0 e 1).
    extremo : {'maximos', 'minimos'}
        Só para ``gumbel``: tipo I de máximos (padrão, ex.: cargas, cheias) ou de mínimos.
    nome : str, opcional
        Rótulo usado em tabelas e gráficos.

    Exemplos
    --------
    >>> R = Variavel('lognormal', media=1200, cv=0.30)
    >>> round(R.desvio, 1)
    360.0
    >>> round(float(R.cdf(600)), 4)  # P(R < 600 kN)
    0.0134
    """

    def __init__(self, tipo: str, media: float, cv: float | None = None, *,
                 desvio: float | None = None, moda: float | None = None,
                 minimo: float | None = None, maximo: float | None = None,
                 extremo: str = "maximos", nome: str | None = None):
        self.tipo = _normalizar_tipo(tipo)
        media = float(media)
        if (cv is None) == (desvio is None):
            raise ValueError("Informe exatamente um entre 'cv' e 'desvio'.")
        if desvio is None:
            if media == 0:
                raise ValueError("Com média zero, informe 'desvio' em vez de 'cv'.")
            desvio = abs(media) * float(cv)
        desvio = float(desvio)
        if desvio <= 0:
            raise ValueError("O desvio padrão (ou o CV) deve ser positivo.")
        self._media = media
        self._desvio = desvio
        self.nome = nome
        self.parametros: dict = {}
        self._dist = self._criar(moda, minimo, maximo, extremo)

    # ------------------------------------------------------------------ criação
    def _criar(self, moda, minimo, maximo, extremo):
        mu, s, t = self._media, self._desvio, self.tipo
        V = s / mu if mu != 0 else math.inf
        if t == "normal":
            self.parametros = {"mu": mu, "sigma": s}
            return stats.norm(loc=mu, scale=s)
        if t == "lognormal":
            if mu <= 0:
                raise ValueError("A lognormal exige média positiva.")
            zeta = math.sqrt(math.log1p(V * V))
            lam = math.log(mu) - 0.5 * zeta * zeta
            self.parametros = {"lambda": lam, "zeta": zeta}
            return stats.lognorm(s=zeta, scale=math.exp(lam))
        if t == "uniforme":
            a, b = mu - math.sqrt(3) * s, mu + math.sqrt(3) * s
            self.parametros = {"a": a, "b": b}
            return stats.uniform(loc=a, scale=b - a)
        if t == "triangular":
            if moda is None:
                a, b, c = mu - math.sqrt(6) * s, mu + math.sqrt(6) * s, mu
            else:
                c = float(moda)
                S = 3 * mu - c
                P = (S * S - c * S + c * c - 18 * s * s) / 3
                disc = S * S - 4 * P
                if disc < 0:
                    raise ValueError("Média, desvio e moda incompatíveis com uma triangular.")
                a, b = (S - math.sqrt(disc)) / 2, (S + math.sqrt(disc)) / 2
                if not (a - 1e-12 <= c <= b + 1e-12):
                    raise ValueError("A moda ficou fora do intervalo [a, b]; "
                                     "reduza o desvio ou aproxime a moda da média.")
            self.parametros = {"a": a, "moda": c, "b": b}
            return stats.triang(c=(c - a) / (b - a), loc=a, scale=b - a)
        if t == "gama":
            if mu <= 0:
                raise ValueError("A gama exige média positiva.")
            k, theta = 1 / V ** 2, mu * V ** 2
            self.parametros = {"k": k, "theta": theta}
            return stats.gamma(a=k, scale=theta)
        if t == "weibull":
            if mu <= 0:
                raise ValueError("A Weibull exige média positiva.")

            def f(k):
                return special.gamma(1 + 2 / k) / special.gamma(1 + 1 / k) ** 2 - 1 - V * V
            k = optimize.brentq(f, 0.05, 500.0, xtol=1e-14)
            lam = mu / special.gamma(1 + 1 / k)
            self.parametros = {"k": k, "lambda": lam}
            return stats.weibull_min(c=k, scale=lam)
        if t == "gumbel":
            alfa = s * math.sqrt(6) / math.pi
            ext = extremo.lower()
            if ext.startswith("max"):
                u = mu - EULER_GAMMA * alfa
                self.parametros = {"u": u, "alfa": alfa, "extremo": "maximos"}
                return stats.gumbel_r(loc=u, scale=alfa)
            if ext.startswith("min"):
                u = mu + EULER_GAMMA * alfa
                self.parametros = {"u": u, "alfa": alfa, "extremo": "minimos"}
                return stats.gumbel_l(loc=u, scale=alfa)
            raise ValueError("extremo deve ser 'maximos' ou 'minimos'.")
        if t == "beta":
            a = 0.0 if minimo is None else float(minimo)
            b = 1.0 if maximo is None else float(maximo)
            if not a < mu < b:
                raise ValueError("A média da beta deve ficar entre 'minimo' e 'maximo'.")
            m = (mu - a) / (b - a)
            v = (s / (b - a)) ** 2
            if v >= m * (1 - m):
                raise ValueError("Desvio grande demais para uma beta nesse intervalo.")
            comum = m * (1 - m) / v - 1
            p, q = m * comum, (1 - m) * comum
            self.parametros = {"alfa": p, "beta": q, "minimo": a, "maximo": b}
            return stats.beta(a=p, b=q, loc=a, scale=b - a)
        raise AssertionError(t)

    @classmethod
    def de_scipy(cls, tipo: str, dist, nome: str | None = None) -> "Variavel":
        """Cria uma :class:`Variavel` a partir de uma distribuição congelada do SciPy.

        Usado pelo ajuste de distribuições, que estima os parâmetros internos.
        A média e o desvio padrão são lidos da própria distribuição.
        """
        obj = cls.__new__(cls)
        obj.tipo = _normalizar_tipo(tipo)
        obj._media = float(dist.mean())
        obj._desvio = float(dist.std())
        obj.nome = nome
        obj.parametros = {"scipy_args": dist.args, "scipy_kwds": dist.kwds}
        obj._dist = dist
        return obj

    # --------------------------------------------------------------- momentos
    @property
    def media(self) -> float:
        """Média :math:`\\mu`."""
        return self._media

    @property
    def desvio(self) -> float:
        """Desvio padrão :math:`\\sigma`."""
        return self._desvio

    @property
    def cv(self) -> float:
        """Coeficiente de variação :math:`V = \\sigma/|\\mu|`."""
        return self._desvio / abs(self._media) if self._media else math.inf

    @property
    def dist(self):
        """Distribuição congelada do SciPy (``scipy.stats.rv_frozen``)."""
        return self._dist

    # --------------------------------------------------------------- funções
    def pdf(self, x):
        """Função densidade de probabilidade (PDF) em ``x``."""
        return self._dist.pdf(x)

    def cdf(self, x):
        """Função de distribuição acumulada (CDF): :math:`F(x) = P(X \\le x)`."""
        return self._dist.cdf(x)

    def ppf(self, p):
        """Inversa da CDF (quantil): valor ``x`` com :math:`F(x) = p`."""
        return self._dist.ppf(p)

    def quantil(self, p):
        """Sinônimo de :meth:`ppf` (ex.: ``quantil(0.05)`` = valor característico inferior)."""
        return self._dist.ppf(p)

    def amostrar(self, n: int, rng=None) -> np.ndarray:
        """Gera ``n`` amostras pela transformada inversa: :math:`x = F^{-1}(U)`, :math:`U \\sim U(0,1)`."""
        rng = np.random.default_rng(rng)
        return self._dist.ppf(rng.random(n))

    def x_de_z(self, z):
        """Transforma normal padrão ``z`` em ``x``: :math:`x = F^{-1}(\\Phi(z))`.

        Usa a cauda superior (``isf``/``sf``) para ``z > 0`` e evita perder
        precisão quando :math:`\\Phi(z)` fica muito próximo de 1.
        """
        z = np.asarray(z, dtype=float)
        if "sigma" in self.parametros:  # forma fechada da normal e da lognormal: exata e bem mais rápida
            return self.parametros["mu"] + self.parametros["sigma"] * z
        if "zeta" in self.parametros:
            return np.exp(self.parametros["lambda"] + self.parametros["zeta"] * z)
        return np.where(z <= 0, self._dist.ppf(stats.norm.cdf(z)),
                        self._dist.isf(stats.norm.sf(z)))

    def z_de_x(self, x):
        """Transforma ``x`` em normal padrão: :math:`z = \\Phi^{-1}(F(x))`."""
        x = np.asarray(x, dtype=float)
        F = self._dist.cdf(x)
        return np.where(F <= 0.5, stats.norm.ppf(F), stats.norm.isf(self._dist.sf(x)))

    def __repr__(self) -> str:
        rot = f"{self.nome}: " if self.nome else ""
        return (f"Variavel({rot}{self.tipo}, media={self._media:.6g}, "
                f"cv={self.cv:.4g}, desvio={self._desvio:.6g})")
