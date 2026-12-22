r"""Projeto inverso por confiabilidade e decisão por custo e risco (Fase 7A e 7B).

O problema direto calcula β de uma geometria. O inverso procura a menor geometria :math:`x` com

.. math::
   \beta(x) \ge \beta_{alvo}

por varredura (acha o intervalo) e bisseção (acha o ponto). A varredura vem antes porque β pode cair
quando a ponta passa para uma camada mais fraca; a bisseção sozinha poderia parar no cruzamento errado.

Custo total esperado, com custo inicial :math:`C_0` e custo da falha :math:`C_f`:

.. math::
   E[C] = C_0(x) + p_f(x)\, C_f

Referências: Ang, A. H-S.; Tang, W. H. *Probability Concepts in Engineering*, 2. ed., Wiley, 2007.
Zhang, J. *Probability analysis in civil engineering*, capítulos 5 e 8.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .form import form
from .importancia import amostragem_importancia
from .monte_carlo import monte_carlo
from .problema import Problema, ResultadoMetodo


@dataclass
class Raiz:
    """Menor geometria que atende ao alvo."""
    exato: float | None      # cruzamento por bisseção
    adotado: float | None    # primeiro candidato da varredura que atende
    recuos: list             # candidatos maiores que deixam de atender
    iteracoes: list          # (inferior, superior, ponto médio, valor) da bisseção


def menor_que_atende(f, alvo: float, candidatos, valores=None, tol: float = 0.01) -> Raiz:
    """Menor ``x`` com ``f(x) >= alvo``.

    ``candidatos`` são as geometrias de obra, em ordem crescente (ex.: a cada 0,5 m). ``tol`` é a
    precisão da bisseção, na unidade de ``x``.

    >>> r = menor_que_atende(lambda L: 0.2 * L, 3.09, np.arange(5, 30, .5))
    >>> r.adotado, round(r.exato, 2)
    (15.5, 15.45)
    """
    x = np.asarray(candidatos, float)
    y = np.array([f(v) for v in x]) if valores is None else np.asarray(valores, float)
    passa = y >= alvo
    if not passa.any():
        return Raiz(None, None, [], [])
    i = int(passa.argmax())
    recuos = [float(v) for v in x[i:][~passa[i:]]]
    if i == 0:
        return Raiz(float(x[0]), float(x[0]), recuos, [])
    a, b, it = float(x[i - 1]), float(x[i]), []
    while b - a > tol:
        m = (a + b) / 2
        v = float(f(m))
        it.append((a, b, m, v))
        a, b = (a, m) if v >= alvo else (m, b)
    return Raiz(b, float(x[i]), recuos, it)


def conferir(problema: Problema, n: int = 1_000_000, semente: int = 1) -> ResultadoMetodo:
    """Confere o FORM por simulação: Monte Carlo ou, com pf abaixo de 1 em 10 mil, amostragem por importância."""
    b = form(problema)
    if b.pf >= 1e-4:
        return monte_carlo(problema, n=n, rng=semente)
    return amostragem_importancia(problema, n=100_000, u_centro=b.u_estrela, rng=semente)


def custo_esperado(custo_inicial, pf, custo_falha):
    """Custo total esperado, :math:`C_0 + p_f C_f`. Aceita vetores."""
    return np.asarray(custo_inicial, float) + np.asarray(pf, float) * custo_falha
