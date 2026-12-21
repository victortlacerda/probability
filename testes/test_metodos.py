"""Métodos de confiabilidade contra soluções exatas.

Critério do roteiro: erro < 1 % nos métodos determinísticos; Monte Carlo e
amostragem por importância dentro do intervalo de confiança.
"""
import numpy as np
import pytest
from scipy import integrate, optimize, stats

from nucleo import Problema, Variavel, analisar, form, fosm, monte_carlo, pem

TODOS = ["fosm", "pem", "form", "monte_carlo", "importancia"]


def _dentro_ic(r, exato, k=3.0):
    """Valor exato dentro de ±k desvios padrão da estimativa por simulação."""
    return abs(r.pf - exato) <= k * r.cv_pf * r.pf


def test_R_S_normais_formula_fechada():
    """β = (μR − μS)/√(σR² + σS²) é exato para R e S normais independentes."""
    R, S = Variavel("normal", 1200, 0.30), Variavel("normal", 600, 0.10)
    beta = 600 / np.hypot(360, 60)
    pf = stats.norm.cdf(-beta)
    res = analisar(lambda R, S: R - S, {"R": R, "S": S}, metodos=TODOS, semente=1,
                   opcoes={"monte_carlo": {"n": 400_000}})
    for m in ("fosm", "pem", "form"):
        assert res[m].beta == pytest.approx(beta, rel=1e-6)
    assert _dentro_ic(res["monte_carlo"], pf)
    assert _dentro_ic(res["importancia"], pf)


def test_normais_correlacionadas():
    """Com correlação, σg² = σR² + σS² − 2ρσRσS (FOSM, PEM e FORM exatos)."""
    R, S = Variavel("normal", 100, 0.2), Variavel("normal", 60, 0.25)
    rho = 0.4
    beta = 40 / np.sqrt(20 ** 2 + 15 ** 2 - 2 * rho * 20 * 15)
    res = analisar(lambda R, S: R - S, {"R": R, "S": S}, metodos=["fosm", "pem", "form", "mc"],
                   correlacao={("R", "S"): rho}, semente=2, opcoes={"monte_carlo": {"n": 400_000}})
    for m in ("fosm", "pem", "form"):
        assert res[m].beta == pytest.approx(beta, rel=1e-6)
    assert _dentro_ic(res["monte_carlo"], stats.norm.cdf(-beta))


def test_lognormais_formula_fechada_e_invariancia_do_form():
    """Para R, S lognormais: β = (λR − λS)/√(ζR² + ζS²).

    O FORM dá esse β exato tanto para g = ln R − ln S quanto para g = R − S
    (a superfície de falha é a mesma), enquanto o FOSM muda com a formulação.
    """
    R, S = Variavel("lognormal", 1200, 0.30), Variavel("lognormal", 600, 0.20)
    pR, pS = R.parametros, S.parametros
    beta = (pR["lambda"] - pS["lambda"]) / np.hypot(pR["zeta"], pS["zeta"])
    v = {"R": R, "S": S}
    r1 = analisar(lambda R, S: R - S, v, metodos=["fosm", "form", "importancia"], semente=3)
    r2 = analisar(lambda R, S: np.log(R) - np.log(S), v, metodos=["fosm", "form"])
    assert r1.form.beta == pytest.approx(beta, rel=1e-5)
    assert r2.form.beta == pytest.approx(beta, rel=1e-5)
    assert abs(r1.fosm.beta - r2.fosm.beta) > 0.1  # FOSM não é invariante
    assert _dentro_ic(r1.importancia, stats.norm.cdf(-beta))


def test_exemplo_da_interface_contra_integracao():
    """R lognormal, S normal: pf exata por integração numérica de ∫ f_S(s) F_R(s) ds."""
    R, S = Variavel("lognormal", 1200, 0.30), Variavel("normal", 600, 0.10)
    pf = integrate.quad(lambda s: S.pdf(s) * R.cdf(s), 0, 1500, limit=200, epsrel=1e-12)[0]
    res = analisar(lambda R, S: R - S, {"R": R, "S": S},
                   metodos=["form", "monte_carlo", "importancia"], semente=4,
                   opcoes={"monte_carlo": {"n": 1_000_000}, "importancia": {"n": 50_000}})
    assert _dentro_ic(res.monte_carlo, pf)
    assert _dentro_ic(res.importancia, pf)
    # FORM é aproximado aqui (S normal, R lognormal), mas fica perto
    assert res.form.pf == pytest.approx(pf, rel=0.05)


def _form_por_otimizacao(prob):
    """β independente: min ||u|| sujeito a G(u) = 0 (SLSQP do SciPy)."""
    cons = {"type": "eq", "fun": lambda u: prob.G_u(u[None, :])[0]}
    melhores = []
    for x0 in np.random.default_rng(0).normal(0, 2, (8, prob.d)):
        r = optimize.minimize(lambda u: u @ u, x0, constraints=[cons], method="SLSQP",
                              options={"ftol": 1e-14, "maxiter": 500})
        if r.success and abs(cons["fun"](r.x)) < 1e-8:
            melhores.append(np.sqrt(r.fun))
    return min(melhores)


@pytest.mark.parametrize("caso", ["produto", "talude", "quadratica"])
def test_form_confere_com_otimizador(caso):
    if caso == "produto":  # g = X1·X2 − 1140 (forma clássica de livro-texto)
        v = {"X1": Variavel("normal", 38, 0.10), "X2": Variavel("normal", 54, 0.05)}
        g, cor = (lambda X1, X2: X1 * X2 - 1140), None
    elif caso == "talude":  # talude infinito seco, c' e φ' correlacionados
        v = {"c": Variavel("lognormal", 8.0, 0.40), "phi": Variavel("normal", 28.0, 0.10),
             "gam": Variavel("normal", 19.0, 0.05)}
        z, i = 4.0, np.radians(30)
        g = lambda c, phi, gam: (c / (gam * z * np.sin(i) * np.cos(i))
                                 + np.tan(np.radians(phi)) / np.tan(i)) - 1
        cor = {("c", "phi"): -0.5}
    else:
        v = {"a": Variavel("gumbel", 10, 0.3), "b": Variavel("weibull", 20, 0.15)}
        g, cor = (lambda a, b: b - 0.05 * a ** 2 - 4), None
    prob = Problema(g, v, cor)
    r = form(prob)
    assert r.convergiu
    assert r.beta == pytest.approx(_form_por_otimizacao(prob), rel=1e-4)
    assert abs(prob.G_u(r.u_estrela[None, :])[0]) < 1e-5


def test_hlrf_e_ihlrf_concordam():
    v = {"X1": Variavel("lognormal", 38, 0.10), "X2": Variavel("gama", 54, 0.05)}
    p = Problema(lambda X1, X2: X1 * X2 - 1140, v)
    assert form(p, metodo="hlrf").beta == pytest.approx(form(p, metodo="ihlrf").beta, rel=1e-6)


def test_importancia_contra_monte_carlo_no_talude():
    """Amostragem por importância e Monte Carlo concordam (talude, c'–φ' correlacionados)."""
    v = {"c": Variavel("lognormal", 8.0, 0.40), "phi": Variavel("normal", 28.0, 0.10)}
    i = np.radians(30)
    g = lambda c, phi: c / (19 * 4 * np.sin(i) * np.cos(i)) + np.tan(np.radians(phi)) / np.tan(i) - 1
    res = analisar(g, v, metodos=["form", "monte_carlo", "importancia"], semente=5,
                   correlacao={("c", "phi"): -0.5},
                   opcoes={"monte_carlo": {"n": 2_000_000}, "importancia": {"n": 100_000}})
    mc, is_ = res.monte_carlo, res.importancia
    dif = abs(mc.pf - is_.pf)
    assert dif <= 3 * np.hypot(mc.cv_pf * mc.pf, is_.cv_pf * is_.pf)


def test_importancia_pf_pequena_com_poucas_amostras():
    """pf ≈ 1e-6: a amostragem por importância chega com CV < 5 % em 20 mil amostras."""
    R, S = Variavel("lognormal", 2000, 0.15), Variavel("lognormal", 600, 0.15)
    pR, pS = R.parametros, S.parametros
    beta = (pR["lambda"] - pS["lambda"]) / np.hypot(pR["zeta"], pS["zeta"])
    pf = stats.norm.cdf(-beta)
    assert 1e-9 < pf < 1e-4
    r = analisar(lambda R, S: R - S, {"R": R, "S": S}, metodos=["importancia"], semente=6,
                 opcoes={"importancia": {"n": 20_000}}).importancia
    assert r.cv_pf < 0.05
    assert _dentro_ic(r, pf)


def test_monte_carlo_cv_alvo_e_ic():
    R, S = Variavel("normal", 10, 0.1), Variavel("normal", 7, 0.1)
    p = Problema(lambda R, S: R - S, {"R": R, "S": S})
    r = monte_carlo(p, n=10_000, cv_alvo=0.02, rng=1)
    assert r.cv_pf <= 0.02
    lo, hi = r.ic
    assert lo < stats.norm.cdf(-3 / np.hypot(1, 0.7)) < hi
    assert len(r.convergencia["n"]) > 10


def test_monte_carlo_sem_falhas():
    p = Problema(lambda R: R - 0.0, {"R": Variavel("normal", 100, 0.01)})
    r = monte_carlo(p, n=10_000, rng=0)
    assert r.pf == 0 and r.ic[0] == 0 and r.ic[1] < 5e-4 and "aviso" in r.detalhes


def test_limite_fator_de_seguranca():
    """g devolvendo FS com limite=1 equivale a g − 1 com limite=0."""
    v = {"R": Variavel("normal", 150, 0.2), "S": Variavel("normal", 100, 0.1)}
    a = analisar(lambda R, S: R / S, v, metodos=["form", "pem"], limite=1.0)
    b = analisar(lambda R, S: R / S - 1, v, metodos=["form", "pem"])
    assert a.form.beta == pytest.approx(b.form.beta, rel=1e-8)
    assert a.pem.beta == pytest.approx(b.pem.beta, rel=1e-8)
    assert a.pem.beta_lognormal is not None


def test_funcao_nao_vetorizada():
    """Função escrita só com math (sem NumPy) é avaliada ponto a ponto."""
    import math
    v = {"R": Variavel("lognormal", 1200, 0.3), "S": Variavel("normal", 600, 0.1)}
    a = analisar(lambda R, S: math.log(R) - math.log(S), v, metodos=["form", "mc"], semente=1,
                 opcoes={"monte_carlo": {"n": 2000}})
    assert a.problema.g.vetorizada is False
    assert a.form.convergiu


def test_contagem_de_avaliacoes_pem():
    v = {k: Variavel("normal", 10, 0.1) for k in "abcd"}
    r = pem(Problema(lambda a, b, c, d: a + b - c - d + 1, v))
    assert r.n_avaliacoes == 16 and np.isclose(r.pesos.sum(), 1)


def test_fosm_contribuicoes_somam_1():
    v = {"c": Variavel("lognormal", 8.0, 0.40), "phi": Variavel("normal", 28.0, 0.10)}
    r = fosm(Problema(lambda c, phi: c / 30 + np.tan(np.radians(phi)) - 1, v, {("c", "phi"): -0.3}))
    assert sum(r.contribuicao.values()) == pytest.approx(1.0)


def test_nomes_errados():
    with pytest.raises(ValueError):
        analisar(lambda A, B: A - B, {"R": Variavel("normal", 1, 0.1),
                                      "S": Variavel("normal", 1, 0.1)})
