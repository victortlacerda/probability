"""Geração de amostras (capítulos 7.1 e 7.2).

* Variáveis isoladas: transformada inversa, :math:`x = F^{-1}(u)`, :math:`u \\sim U(0,1)`.
* Variáveis correlacionadas (ex.: coesão efetiva c' e ângulo de atrito efetivo
  φ'): normais padrão independentes :math:`\\mathbf{u}`, correlação por Cholesky
  :math:`\\mathbf{z} = \\mathbf{L}\\mathbf{u}` e marginais pela transformação de
  Nataf :math:`x_i = F_i^{-1}(\\Phi(z_i))`.
* Opcional: amostragem por hipercubo latino (LHS, *Latin hypercube sampling*),
  que estratifica cada marginal e reduz a variância das médias estimadas.

Referência: Ang & Tang (2007), cap. 8; McKay, M. D.; Beckman, R. J.;
Conover, W. J. *Technometrics*, 21(2), 239-245, 1979.
"""
from __future__ import annotations

import numpy as np
from scipy import stats

from .distribuicoes import Variavel
from .problema import matriz_correlacao
from .transformacao import Nataf


def transformada_inversa(variavel: Variavel, n: int, rng=None) -> np.ndarray:
    """Amostra uma variável isolada pela transformada inversa :math:`x = F^{-1}(U)`."""
    return variavel.amostrar(n, rng)


def normais_padrao(n: int, d: int, rng=None, metodo: str = "mc") -> np.ndarray:
    """Matriz (n, d) de normais padrão independentes.

    ``metodo='mc'`` = amostragem aleatória simples; ``'lhs'`` = hipercubo latino.
    """
    rng = np.random.default_rng(rng)
    if metodo == "mc":
        return rng.standard_normal((n, d))
    if metodo == "lhs":
        p = (rng.permuted(np.tile(np.arange(n), (d, 1)), axis=1).T
             + rng.random((n, d))) / n
        return stats.norm.ppf(p)
    raise ValueError("metodo deve ser 'mc' ou 'lhs'.")


def amostrar(variaveis: dict, n: int, correlacao=None, rng=None,
             metodo: str = "mc") -> dict:
    """Gera ``n`` amostras conjuntas das variáveis.

    Parâmetros
    ----------
    variaveis : dict[str, Variavel]
    n : int
    correlacao : dict ou array, opcional
        Ex.: ``{('c', 'phi'): -0.5}``.
    rng : int ou numpy.random.Generator, opcional
    metodo : {'mc', 'lhs'}

    Retorna
    -------
    dict[str, numpy.ndarray]

    Exemplos
    --------
    >>> v = {'c': Variavel('lognormal', 10, 0.4), 'phi': Variavel('normal', 30, 0.1)}
    >>> a = amostrar(v, 20000, {('c', 'phi'): -0.5}, rng=0)
    >>> round(float(np.corrcoef(a['c'], a['phi'])[0, 1]), 1)
    -0.5
    """
    nomes = list(variaveis)
    nataf = Nataf([variaveis[k] for k in nomes], matriz_correlacao(nomes, correlacao))
    X = nataf.u_para_x(normais_padrao(n, len(nomes), rng, metodo))
    return {k: X[:, i] for i, k in enumerate(nomes)}
