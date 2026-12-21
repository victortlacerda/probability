"""Fase 3: fórmulas de Aoki, métodos semiempíricos, estaqueamento e norma."""
import math
from pathlib import Path

import numpy as np
import pytest

from geotecnia import estaqueamento as eq
from geotecnia.capacidade_estacas import METODOS, Estaca, Sondagem, SondagemCurta, capacidade
from geotecnia.cravacao import resistencia_nega
from nucleo import (Variavel, analisar, beta_fs, cv_carga_total, decompor_fs, fs_para_beta, pf_fs)

EX = Path(__file__).parents[1] / "dados" / "exemplo_aoki"


@pytest.mark.parametrize("fs,vR,vS,beta", [(2.08, .117, .081, 4.22), (2.00, .197, .081, 2.48), (3.37, .215, .117, 3.24)])
def test_casos_publicados(fs, vR, vS, beta):
    assert float(beta_fs(fs, vR, vS, "normal")) == pytest.approx(beta, abs=.02)


def test_batista_pf():
    assert float(pf_fs(3.37, .215, .117, "normal")) == pytest.approx(6.0e-4, rel=.05)


def test_curso_8_1_e_8_2():
    vq = cv_carga_total(.2, .07, .29)
    vfs = math.hypot(.2, vq)
    assert vq == pytest.approx(.076, abs=5e-4)
    assert vfs == pytest.approx(.214, abs=5e-4)
    assert math.log(2.5 / math.sqrt(1 + vfs ** 2)) / math.sqrt(math.log(1 + vfs ** 2)) == pytest.approx(4.22, abs=.01)
    assert float(beta_fs(2.5, .2, vq)) == pytest.approx(4.22, abs=.03)  # exata, sem a aproximação do curso


@pytest.mark.parametrize("dist", ["normal", "lognormal"])
def test_inversa_e_form(dist):
    assert float(beta_fs(fs_para_beta(3, .2, .1, dist), .2, .1, dist)) == pytest.approx(3)
    r = analisar(lambda R, S: R - S, {"R": Variavel(dist, 2, .2), "S": Variavel(dist, 1, .1)}, metodos=["form"])
    assert r["form"].beta == pytest.approx(float(beta_fs(2, .2, .1, dist)), rel=1e-3)
    assert fs_para_beta(6, .2, .1, "normal") == float("inf")


def test_decomposicao():
    dc = decompor_fs(2.08, .117, .081)
    assert dc.gama_S * dc.gama_R * dc.gama_f_gama_m == pytest.approx(2.08)
    assert dc.fs_caracteristico == pytest.approx(2.08 * (1 - 1.645 * .117) / (1 + 1.645 * .081))
    assert decompor_fs(2, .7, .1).gama_f_gama_m == 0


# ---------- métodos semiempíricos, contas à mão ----------
@pytest.fixture
def furo():
    """Areia com N = 12 constante, leituras de 1 a 14 m."""
    return Sondagem("F", 0, 0, 0, np.arange(1, 15), np.full(14, 12.), ["areia"] * 14)


def test_aoki_velloso(furo):
    e = Estaca("hélice contínua", .4)
    r = capacidade(furo, e, "Aoki-Velloso", 0, 10, limitar_ponta=False)
    assert r.ponta == pytest.approx(1000 * 12 / 2 * math.pi * .4 ** 2 / 4)          # K N / F1 . Ap
    assert r.lateral == pytest.approx(.014 * 1000 * 12 / 4 * math.pi * .4 * 10)      # αKN / F2 . U L
    p = Estaca("pré-moldada", .4, "quadrada")
    assert capacidade(furo, p, "Aoki-Velloso", 0, 10).ponta == pytest.approx(1000 * 12 / 1.5 * .16)


def test_decourt_quaresma(furo):
    r = capacidade(furo, Estaca("hélice contínua", .4), "Décourt-Quaresma", 0, 10, limitar_ponta=False)
    assert r.ponta == pytest.approx(.3 * 400 * 12 * math.pi * .04)
    assert r.lateral == pytest.approx(10 * (12 / 3 + 1) * math.pi * .4 * 10)


def test_teixeira(furo):
    r = capacidade(furo, Estaca("raiz", .4), "Teixeira", 0, 10, limitar_ponta=False)
    assert r.ponta == pytest.approx(260 * 12 * math.pi * .04)
    assert r.lateral == pytest.approx(6 * 12 * math.pi * .4 * 10)
    assert capacidade(furo, Estaca("hélice contínua", .4), "Teixeira", 0, 10).avisos


def test_ponta_limitada_e_tres_valores(furo):
    e = Estaca("escavada", .4)
    r = capacidade(furo, e, "Aoki-Velloso", 0, 3)
    assert r.ponta_calculada > r.lateral and r.ponta == r.lateral
    furo.nspt[9:11] = 20, 30  # 10 m e 11 m
    v = [capacidade(furo, e, "Aoki-Velloso", 0, 10, k, False) for k in (-1, 0, 1)]
    assert [a.ponta / v[0].ponta for a in v] == pytest.approx([1, 20 / 12, 30 / 12])
    assert len({round(a.lateral, 9) for a in v}) == 1


@pytest.mark.parametrize("m", METODOS)
def test_sondagem_curta(furo, m):
    with pytest.raises(SondagemCurta):
        capacidade(furo, Estaca("raiz", .3), m, 0, 13.5)


def test_nega():
    # Wr = 40, Wp = 38, h = 0,8 m, nega de 20 mm/10 golpes = 0,002 m
    dyn = 40 ** 2 * 38 * .8 / (.002 * 78 ** 2)
    assert resistencia_nega("Brix", 40, 38, .8, 20, False) == pytest.approx(dyn)
    assert resistencia_nega("Brix", 40, 38, .8, 20) == pytest.approx(dyn * 2 / 5)
    assert resistencia_nega("Holandeses", 40, 38, .8, 20, False) == pytest.approx(dyn * 78 / 38)


# ---------- estaqueamento ----------
@pytest.fixture(scope="module")
def projeto():
    T = {k: eq.validar(eq.ler_csv((EX / f"{k}.csv").read_bytes()), k) for k in eq.COLUNAS}
    op = eq.Opcoes(Estaca("hélice contínua", .4), "Décourt-Quaresma", 16, 99.0, vies_cv=.21)
    return T, eq.montar_sondagens(T["sondagens"]), op


def test_equilibrio_das_cargas(projeto):
    T, furos, op = projeto
    r = eq.analisar_projeto(furos, T["estacas"], T["cargas"], op)
    assert r.estacas.S.sum() == pytest.approx(T["cargas"].carga_permanente.sum() + T["cargas"].carga_variavel.sum())
    assert len(r.amostra_unica) == 15 and len(r.amostra_R) == 3 * len(T["estacas"])


def test_monte_carlo_confere(projeto):
    T, furos, op = projeto
    r = eq.analisar_projeto(furos, T["estacas"], T["cargas"], eq.replace(op, comprimento=13.))
    mc = eq.monte_carlo_estaqueamento(r)
    # as duas contas independentes: média da pf por estaca e simulação física
    assert r.estacas.pf_lognormal.mean() == pytest.approx(mc["pf"], rel=.05)
    assert r.pf() == pytest.approx(mc["pf"], rel=.35)


def test_voronoi_igual_ao_mais_proximo(projeto):
    from matplotlib.path import Path as Poligono
    _, furos, _ = projeto
    pol = eq.poligonos_voronoi(furos, (-5, 35, -5, 25))
    area = sum(.5 * abs(np.dot(p[:, 0], np.roll(p[:, 1], 1)) - np.dot(p[:, 1], np.roll(p[:, 0], 1))) for p in pol)
    assert area == pytest.approx(40 * 30)
    xy = np.random.default_rng(1).uniform([-4, -4], [34, 24], (200, 2))
    idx, _ = eq.furo_mais_proximo(xy, furos)
    assert all(Poligono(pol[i]).contains_point(p) for p, i in zip(xy, idx))


def test_varredura_melhora_e_para_na_sondagem(projeto):
    T, furos, op = projeto
    v = eq.varrer_comprimentos(furos, T["estacas"], T["cargas"], op, range(8, 40))
    assert v.beta_lognormal.is_monotonic_increasing
    assert v.comprimento.max() == 19  # furos de 22 m, boca mais alta em 100,2 e arrasamento em 99,0


def test_nbr(projeto):
    T, furos, op = projeto
    r = eq.analisar_projeto(furos, T["estacas"], T["cargas"], op)
    n = eq.verificar_nbr6122(r)
    R = np.array(list(r.R_furos.values()))
    assert n["caracteristica"]["Rk"] == pytest.approx(min(R.mean() / 1.29, R.min() / 1.15))
    assert (eq.xi(8), eq.xi(12)) == ((1.27, 1.13), (1.27, 1.11))


def test_cravacao(projeto):
    T, _, op = projeto
    r = eq.analisar_cravacao(T["estacas"], T["cargas"], T["cravacao"], op)
    assert r.v_solo > .1 and "caracteristica" not in eq.verificar_nbr6122(r)


def test_vies():
    assert eq.vies_sugerido("pré-moldada", "Teixeira")[0] == 1
    assert eq.vies_sugerido("pré-moldada", "Teixeira", True)[0] == 1.84
    assert eq.vies_sugerido("raiz", "Teixeira")[:2] == (1.0, .30)


def test_leitura_brasileira_e_erros():
    df = eq.validar(eq.ler_csv("pilar;carga_permanente;carga_variavel\nP1;1.250,5;300\n".encode("cp1252")), "cargas")
    assert df.carga_permanente[0] == 1250.5
    assert eq._nspt("30/15") == 60
    with pytest.raises(ValueError, match="linha 2, coluna carga_variavel"):
        eq.validar(eq.ler_csv("pilar;carga_permanente;carga_variavel\nP1;100;x\n"), "cargas")
    with pytest.raises(ValueError, match="faltam as colunas"):
        eq.validar(eq.ler_csv("pilar;x\nP1;1\n"), "cargas")
    est = eq.validar(eq.ler_csv("estaca;pilar;x;y\nE1;P9;0;0\n"), "estacas")
    with pytest.raises(ValueError, match="P9"):
        eq.cargas_por_estaca(est, df)


# ---------- app ----------
def _abrir():
    teste = pytest.importorskip("streamlit.testing.v1")
    pytest.importorskip("reportlab")
    app = Path(__file__).parents[1] / "apps" / "aoki_probabilistico" / "app.py"
    return teste.AppTest.from_file(str(app), default_timeout=120).run()


def _clicar(at, rotulo):
    return next(b for b in at.button if b.label == rotulo).click().run()


def test_app_projeto_e_relatorio():
    at = _abrir()
    assert not at.exception and not at.error
    at = _clicar(at, "Gerar relatório")
    assert not at.exception
    assert at.session_state["pdf"][1][:5] == b"%PDF-"
    at = _clicar(at, "Casos publicados")
    assert not at.exception and len(at.session_state["solucoes"]) == 3
    at = _clicar(at, "Conferir com a biblioteca da Fase 1")
    assert not at.exception


def test_app_cravacao_e_comprimento_excessivo():
    at = _abrir()
    next(n for n in at.number_input if n.label == "Comprimento (m)").set_value(30.0).run()
    assert not at.exception and "sondagem" in at.error[0].value.lower()
    at.radio[1].set_value("Diário de cravação (obra executada)").run()
    assert not at.exception and not at.error
    at = _clicar(at, "Gerar relatório")
    assert not at.exception and at.session_state["pdf"][1][:5] == b"%PDF-"
