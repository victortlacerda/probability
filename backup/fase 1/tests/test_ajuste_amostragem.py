"""Ajuste por máxima verossimilhança, testes de aderência, Nataf e amostragem correlacionada."""
import numpy as np
import pytest

from nucleo import Nataf, Variavel, ajustar, amostrar, correlacao_nataf, estatistica_ad


def test_ajuste_identifica_lognormal():
    x = Variavel("lognormal", media=20, cv=0.35).amostrar(3000, rng=7)
    res = ajustar(x, tipos=["normal", "lognormal", "gama", "weibull", "gumbel"])
    assert res[0].tipo == "lognormal"
    assert res[0].variavel.media == pytest.approx(20, rel=0.03)
    assert res[0].variavel.cv == pytest.approx(0.35, rel=0.06)


def test_ajuste_normal_bootstrap_nao_rejeita():
    x = Variavel("normal", media=30, cv=0.1).amostrar(300, rng=11)
    r = ajustar(x, tipos=["normal"], bootstrap=200, semente=1)[0]
    assert r.ks_p > 0.05 and r.ad_p > 0.05


def test_ad_rejeita_distribuicao_errada():
    x = Variavel("lognormal", media=10, cv=0.8).amostrar(1000, rng=2)
    res = {r.tipo: r for r in ajustar(x, tipos=["normal", "lognormal"])}
    assert res["normal"].ad > 10 * res["lognormal"].ad


def test_estatistica_ad_valor_tabelado():
    # amostra uniforme ideal: F(x_i) = (i - 0,5)/n -> A² pequeno (< 0,1)
    n = 50
    x = (np.arange(1, n + 1) - 0.5) / n
    assert estatistica_ad(x, lambda t: t) < 0.1


def test_nataf_lognormais_solucao_fechada():
    a, b, rho = Variavel("lognormal", 10, 0.5), Variavel("lognormal", 30, 0.3), 0.6
    exato = np.log(1 + rho * 0.5 * 0.3) / np.sqrt(np.log(1 + 0.25) * np.log(1 + 0.09))
    assert correlacao_nataf(a, b, rho) == pytest.approx(exato, abs=1e-6)


def test_nataf_normais_identidade():
    a, b = Variavel("normal", 0, desvio=1), Variavel("normal", 5, 0.2)
    assert correlacao_nataf(a, b, -0.4) == -0.4


def test_nataf_ida_e_volta():
    vs = [Variavel("lognormal", 10, 0.4), Variavel("normal", 30, 0.1), Variavel("gumbel", 5, 0.3)]
    R = np.array([[1, -0.5, 0.2], [-0.5, 1, 0.0], [0.2, 0.0, 1]])
    nat = Nataf(vs, R)
    u = np.random.default_rng(0).standard_normal((50, 3))
    assert np.allclose(nat.x_para_u(nat.u_para_x(u)), u, atol=1e-8)


def test_amostragem_correlacionada_reproduz_rho():
    v = {"c": Variavel("lognormal", 10, 0.4), "phi": Variavel("normal", 30, 0.1)}
    a = amostrar(v, 400_000, {("c", "phi"): -0.5}, rng=5)
    assert np.corrcoef(a["c"], a["phi"])[0, 1] == pytest.approx(-0.5, abs=0.01)
    assert a["c"].mean() == pytest.approx(10, rel=0.01)


def test_lhs_preserva_marginal():
    v = {"x": Variavel("gama", 5, 0.5)}
    a = amostrar(v, 1000, rng=1, metodo="lhs")
    assert a["x"].mean() == pytest.approx(5, rel=0.005)


def test_correlacao_impossivel():
    with pytest.raises(ValueError):
        correlacao_nataf(Variavel("lognormal", 1, 2.0), Variavel("lognormal", 1, 2.0), -0.9)
