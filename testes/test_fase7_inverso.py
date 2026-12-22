"""Fase 7: projeto inverso, custo × risco e bloco de coroamento como sistema."""
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from scipy import integrate, stats
from scipy.optimize import linprog

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from apps.aoki_probabilistico import analise as A
from apps.aoki_probabilistico import inverso as I
from apps.aoki_probabilistico.memoria_inverso import montar
from geotecnia.bloco_sistema import GIRO, Incertezas, arranjo, capacidade_bloco, correlacao_espacial, daniels, fracoes_de_carga, pf_bloco
from geotecnia.projeto_inverso import Acoes, Tubulao, avaliar_tubulao, problema_confiabilidade
from nucleo import beta_fs, conferir, form, menor_que_atende, paralelo, serie

INC = Incertezas(cv_carga=.08, cv_metodo=.30, cv_solo=.20)


@pytest.fixture(scope="module")
def contexto():
    return A.analisar(A.exemplo())


# ------------------------------------------------------------------ 7C: validações pedidas no roteiro
@pytest.mark.parametrize("n", [2, 3, 4, 6])
@pytest.mark.parametrize("psi", [0, .5, 1])
@pytest.mark.parametrize("giro", GIRO)
def test_correlacao_total_igual_estaca_isolada(n, psi, giro):
    r = pf_bloco(500 * n, 1000, arranjo(n, 1.2), INC, rho=1, psi=psi, giro=giro)
    v = np.sqrt((1 + .3 ** 2) * (1 + .2 ** 2) - 1)
    assert r.pf == pytest.approx(stats.norm.sf(beta_fs(2, v, .08)), rel=1e-9)
    assert r.pf == pytest.approx(r.pf_estaca, rel=1e-9)


def _daniels_exato(n, inc=INC):
    zS, zM, zV = inc.zetas
    z = np.hypot(zM, zV)
    F = lambda r: stats.norm.cdf((np.log(np.maximum(r, 1e-300) / 2) + z * z / 2) / z)
    return integrate.quad(lambda u: stats.norm.pdf(u) * daniels(n * np.exp(zS * u - zS ** 2 / 2), n, F), -9, 9, epsabs=0, epsrel=1e-9, limit=300)[0]


@pytest.mark.parametrize("n", [1, 2, 3, 4, 6])
def test_independentes_igual_sistema_paralelo_com_redistribuicao(n):
    r = pf_bloco(500 * n, 1000, arranjo(n, 1.2), INC, rho=0, n=200_000)
    assert r.pf == pytest.approx(_daniels_exato(n), rel=max(4 * r.cv_pf, 1e-8))


def test_daniels_duas_estacas_por_algebra_de_eventos():
    # carga fixa: falha se as duas rompem com x/2, ou se uma rompe e a outra não suporta x
    F = stats.norm(1, .2).cdf
    x = 1.6
    p, q = F(x / 2), F(x)
    assert daniels(x, 2, F) == pytest.approx(paralelo(pfs=[p, p])["independentes"] + 2 * p * (q - p))


def test_independentes_ductil_e_soma_das_resistencias():
    r = pf_bloco(1000, 1000, arranjo(2, 1.2), INC, rho=0, psi=1, n=200_000)
    assert r.pf == pytest.approx(0.0061685743, rel=4 * r.cv_pf)  # convolução numérica


def test_limites_do_sistema():
    r = pf_bloco(2000, 1000, arranjo(4, 1.2), Incertezas(1e-6, 0, .3), rho=0, n=100_000)
    p = [r.pf_estaca] * 4
    assert paralelo(pfs=p)["independentes"] < r.pf < r.pf_primeira
    assert r.pf_primeira == pytest.approx(serie(pfs=p)["independentes"], rel=.03)


def test_capacidade_formulas_e_estatica():
    rng = np.random.default_rng(0)
    for n in (2, 3, 4, 5, 6):
        xy, R = arranjo(n, 1.2), np.exp(.3 * rng.standard_normal((100, n)))
        o = np.sort(R, axis=1)
        assert np.allclose(capacidade_bloco(R, xy), (o * np.arange(n, 0, -1)).max(axis=1))
        assert np.allclose(capacidade_bloco(R, xy, psi=1), R.sum(axis=1))
    # giro livre: 2 e 3 estacas são isostáticas, falham na primeira ruptura
    for n in (2, 3):
        R = np.exp(.3 * rng.standard_normal((50, n)))
        assert np.allclose(capacidade_bloco(R, arranjo(n, 1.2), psi=1, giro="livre"), n * R.min(axis=1))


def test_giro_livre_ductil_contra_programacao_linear():
    """O teorema estático limita a capacidade: o app nunca passa do máximo e no bloco de 4 estacas coincide."""
    rng = np.random.default_rng(1)
    for n, ex, ey in ((4, 0, 0), (6, .2, .1)):
        xy = arranjo(n, 1.2)
        R = np.exp(.25 * rng.standard_normal((60, n)))
        T = capacidade_bloco(R, xy, ex, ey, 1, "livre")
        L = [-linprog(np.r_[-1, np.zeros(n)], A_eq=np.c_[-np.array([1, ex, ey]), np.c_[np.ones(n), xy].T], b_eq=np.zeros(3),
                      bounds=[(0, None)] + [(0, v) for v in r]).fun for r in R]
        assert np.all(T <= np.array(L) * (1 + 1e-6)) and np.all(T >= .9 * np.array(L))
        if n == 4:
            assert np.allclose(T, L)


def test_momento_sem_equilibrio_e_entradas():
    assert capacidade_bloco([[1, 1]], arranjo(2, 1), ey=.1, giro="livre")[0] == 0
    w = fracoes_de_carga(arranjo(4, 1.2), ex=.12)
    assert w.sum() == pytest.approx(1) and w.max() == pytest.approx(.25 + .12 * .6 / (4 * .36))
    assert correlacao_espacial(arranjo(2, 1.2), 50)[0, 1] == pytest.approx(np.exp(-2.4 / 50))
    for ruim in ({"rho": 2}, {"theta_h": 0}, {"psi": 2}, {"giro": "x"}):
        with pytest.raises(ValueError):
            pf_bloco(1000, 1000, arranjo(2, 1.2), **ruim)


def test_redundancia_depende_da_correlacao():
    f = lambda **k: pf_bloco(3000, 1000, arranjo(6, 1.2), INC, psi=1, **k).pf
    assert f(rho=0) < f(rho=.5) < f() < f(rho=1)


# ------------------------------------------------------------------ 7A
def test_menor_que_atende_com_recuo_e_sem_solucao():
    y = {1: 0, 2: 3, 3: 1, 4: 4}
    r = menor_que_atende(lambda x: y[round(x)], 2, [1, 2, 3, 4], tol=1)
    assert r.adotado == 2 and r.recuos == [3]
    assert menor_que_atende(lambda x: x, 9, [1, 2]).adotado is None


def test_form_do_inverso_igual_formula_fechada():
    # sem carga variável, R e S são lognormais e β tem fórmula exata
    p = problema_confiabilidade(2000, .2, 1, .3, Acoes(1000, 0, .1, .3))
    v = np.sqrt((1 + .2 ** 2) * (1 + .3 ** 2) - 1)
    assert form(p).beta == pytest.approx(float(beta_fs(2, v, .1)), abs=1e-6)
    n = problema_confiabilidade(2000, .2, 1, .3, Acoes(1000, 0, .1, .3), "normal")
    assert form(n).beta == pytest.approx(float(beta_fs(2, v, .1, "normal")), abs=1e-6)


def test_projeto_inverso_do_exemplo(contexto):
    v = I.analisar(contexto, {})
    t = v.todo
    b = {p["x"]: p["beta"] for p in t.pontos}
    assert b[t.alvo.adotado] >= v.beta_alvo > b[t.alvo.adotado - .5]
    assert t.alvo.adotado - .5 < t.alvo.exato <= t.alvo.adotado
    assert v.simulacao.beta == pytest.approx(b[t.alvo.adotado], abs=.05)
    c = v.custos
    assert c["total"][c["otimo"]] == c["total"].min() and np.allclose(c["total"], c["inicial"] + c["risco"])
    assert len(I.para_tela(v)["figuras"]) == 3
    assert len(montar(v).blocos) > 40


def test_terreno_homogeneo_encurta_e_variavel_alonga(contexto):
    """Passo 5 do roteiro: o ganho depende da dispersão."""
    pouco = replace(contexto, res=replace(contexto.res, opcoes=replace(contexto.res.opcoes, vies_cv=.10)))
    assert I.analisar(pouco, {}).todo.diferenca < 0 < I.analisar(contexto, {}).todo.diferenca


def test_custo_de_falha_alonga_o_otimo_e_fixos_nao(contexto):
    x = lambda **k: (lambda c: c["x"][c["otimo"]])(I.analisar(contexto, k).custos)
    assert x(falha_dano=0, falha_reforco=5000, falha_atraso=0) < x() == x(custo_bloco=5000, custo_mobilizacao=0)


@pytest.mark.parametrize("e", [{"variavel": "diametro"}, {"distribuicao": "normal"}, {"alvo": I.BETA_PROPRIO, "alvo_beta": 6}, {"alvo": I.PF_PROPRIA, "alvo_n": 50}, {"carga": "media", "com_prova": True}])
def test_opcoes_e_memoria(contexto, e):
    v = I.analisar(contexto, e)
    I.para_tela(v)
    montar(v)


def test_erros_em_portugues(contexto):
    for e, txt in (({"passo": "abc"}, "Passo"), ({"de": 9, "ate": 5}, "Faixa"), ({"custo_metro": -1}, "negativos"), ({"de": 40, "ate": 50}, "sondagem")):
        with pytest.raises(ValueError, match=txt):
            I.analisar(contexto, e)
    p = A.exemplo()
    p.update(fonte="cravacao", tipo="pré-moldada")
    with pytest.raises(ValueError, match="sondagens"):
        I.analisar(A.analisar(p), {})


# ------------------------------------------------------------------ tubulão: valores de controle do app tubulao
def test_tubulao_inverso():
    N = (3, 4, 5, 6, 8, 9, 11, 12, 14, 16, 17, 18, 20, 22, 24, 25, 27, 28, 30, 32)
    t, ac = Tubulao(tuple(range(1, 21)), N, Df=.80), Acoes(2400, 600)
    r = avaliar_tubulao(t, ac, 8, 2.60)
    assert (r["N"], r["W"], r["beta"]) == pytest.approx((16.1666667, 191.797687, 2.369726), rel=1e-6)
    assert conferir(r["problema"]).beta == pytest.approx(r["beta"], abs=.03)
    x = np.round(np.arange(.8, 3.01, .05), 2)
    assert menor_que_atende(lambda b: avaliar_tubulao(t, ac, 8, b)["beta"], 2.33, x).adotado == pytest.approx(2.60)
    assert menor_que_atende(lambda b: avaliar_tubulao(t, ac, 8, b)["FS"], 3, x).adotado == pytest.approx(2.80)
