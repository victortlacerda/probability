"""Sistemas em série e em paralelo."""
import numpy as np
import pytest
from scipy import stats

from nucleo import (Problema, Variavel, analisar, correlacao_modos, form, g_paralelo,
                    g_serie, paralelo, phi2, serie)


def test_phi2():
    assert phi2(0, 0, 0) == pytest.approx(0.25)
    assert phi2(0, 0, 0.5) == pytest.approx(0.25 + np.arcsin(0.5) / (2 * np.pi))
    assert phi2(-4, -4, 0) == pytest.approx(stats.norm.cdf(-4) ** 2, rel=1e-8)


def test_serie_independentes_e_limites():
    p = [1e-3, 5e-4, 2e-4]
    r = serie(pfs=p)
    exato = 1 - np.prod(1 - np.array(p))
    assert r["independentes"] == pytest.approx(exato)
    assert r["boole"][0] <= exato <= r["boole"][1]
    r2 = serie(pfs=p, correlacao=np.eye(3))
    lo, hi = r2["ditlevsen"]
    assert lo <= exato * (1 + 1e-9) and exato <= hi * (1 + 1e-9)
    assert r2["primeira_ordem"] == pytest.approx(exato, rel=1e-4)


def test_serie_correlacao_perfeita():
    r = serie(betas=[3.0, 3.5], correlacao=np.ones((2, 2)))
    assert r["primeira_ordem"] == pytest.approx(stats.norm.cdf(-3.0), rel=1e-6)
    assert r["ditlevsen"][0] == pytest.approx(stats.norm.cdf(-3.0), rel=1e-6)


def test_paralelo():
    r = paralelo(pfs=[0.01, 0.02], correlacao=np.eye(2))
    assert r["independentes"] == pytest.approx(2e-4)
    assert r["primeira_ordem"] == pytest.approx(2e-4, rel=1e-6)
    assert r["positivos"] == (pytest.approx(2e-4), 0.01)


def test_sistema_serie_ditlevsen_contem_monte_carlo():
    """Dois modos que compartilham a carga S: Ditlevsen (via FORM) contém o Monte Carlo."""
    v = {"R1": Variavel("normal", 10, 0.15), "R2": Variavel("normal", 11, 0.15),
         "S": Variavel("normal", 5, 0.30)}
    g1 = lambda R1, S: R1 - S
    g2 = lambda R2, S: R2 - S
    f1 = form(Problema(lambda R1, R2, S: g1(R1, S), v))
    f2 = form(Problema(lambda R1, R2, S: g2(R2, S), v))
    rho = correlacao_modos([f1, f2])
    lim = serie(betas=[f1.beta, f2.beta], correlacao=rho)
    mc = analisar(g_serie(g1, g2), v, metodos=["mc"], semente=9,
                  opcoes={"monte_carlo": {"n": 2_000_000}}).monte_carlo
    lo, hi = lim["ditlevsen"]
    tol = 3 * mc.cv_pf * mc.pf
    assert lo - tol <= mc.pf <= hi + tol
    assert lim["primeira_ordem"] == pytest.approx(mc.pf, abs=tol)  # modos lineares: exato


def test_sistema_paralelo_monte_carlo():
    v = {"R1": Variavel("normal", 10, 0.15), "R2": Variavel("normal", 11, 0.15),
         "S": Variavel("normal", 5, 0.30)}
    g1 = lambda R1, S: R1 - S
    g2 = lambda R2, S: R2 - S
    f1 = form(Problema(lambda R1, R2, S: g1(R1, S), v))
    f2 = form(Problema(lambda R1, R2, S: g2(R2, S), v))
    ref = paralelo(betas=[f1.beta, f2.beta], correlacao=correlacao_modos([f1, f2]))
    mc = analisar(g_paralelo(g1, g2), v, metodos=["mc"], semente=10,
                  opcoes={"monte_carlo": {"n": 2_000_000}}).monte_carlo
    assert ref["primeira_ordem"] == pytest.approx(mc.pf, abs=3 * mc.cv_pf * mc.pf)
