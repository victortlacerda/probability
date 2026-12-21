"""Mesma média e mesmo desvio padrão, distribuições diferentes.

O FOSM e o PEM (Rosenblueth simétrico) só enxergam os dois primeiros momentos
e dão o mesmo β; o FORM e o Monte Carlo enxergam a cauda e mostram que a
resistência lognormal dá pf menor que a normal quando a falha está na cauda
inferior da resistência.
"""
import pytest

from nucleo import Variavel, analisar


@pytest.fixture(scope="module")
def resultados():
    S = Variavel("normal", 600, 0.10)
    saida = {}
    for tipo in ("normal", "lognormal"):
        R = Variavel(tipo, 1200, 0.30)
        saida[tipo] = analisar(lambda R, S: R - S, {"R": R, "S": S},
                               metodos=["fosm", "pem", "form", "monte_carlo"], semente=8,
                               opcoes={"monte_carlo": {"n": 1_000_000}})
    return saida


def test_metodos_de_momentos_nao_distinguem(resultados):
    n, l = resultados["normal"], resultados["lognormal"]
    assert n.fosm.beta == pytest.approx(l.fosm.beta, rel=1e-6)
    assert n.pem.beta == pytest.approx(l.pem.beta, rel=1e-9)


def test_form_e_monte_carlo_distinguem(resultados):
    n, l = resultados["normal"], resultados["lognormal"]
    assert l.form.beta > n.form.beta + 0.3
    assert l.monte_carlo.pf < 0.5 * n.monte_carlo.pf
    # o Monte Carlo confirma o FORM nos dois casos (±5 %)
    for r in (n, l):
        assert r.form.pf == pytest.approx(r.monte_carlo.pf, rel=0.05)
