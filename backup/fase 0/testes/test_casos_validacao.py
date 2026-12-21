"""Testes da Fase 0.

1. Confere a estrutura de testes/casos_validacao.yaml.
2. Recalcula os casos de fórmula fechada, que não dependem da biblioteca.

Os casos que exigem FOSM, PEM, FORM, Monte Carlo ou bayes passam a ser
testados na Fase 1, quando o pacote nucleo for implementado.
"""
from pathlib import Path

import numpy as np
import pytest
import yaml
from scipy import stats

ARQ = Path(__file__).with_name("casos_validacao.yaml")
CASOS = yaml.safe_load(ARQ.read_text(encoding="utf-8"))["casos"]
POR_ID = {c["id"]: c for c in CASOS}
CAMPOS = {"id", "fonte", "metodo", "esperado", "fase", "status"}
STATUS = {"reproduzido", "corrigido", "aproximado"}


@pytest.mark.parametrize("caso", CASOS, ids=[c["id"] for c in CASOS])
def test_estrutura(caso):
    falta = CAMPOS - caso.keys()
    assert not falta, f"campos ausentes: {falta}"
    assert caso["status"] in STATUS
    assert 0 <= caso["fase"] <= 10
    if caso["status"] == "corrigido":
        assert "nota" in caso, "caso corrigido precisa explicar o erro do slide"


def test_ids_unicos():
    ids = [c["id"] for c in CASOS]
    assert len(ids) == len(set(ids))


# ---------- fórmulas fechadas ----------

def cov_q(rho, cd, cl):
    return np.sqrt(cd**2 + rho**2 * cl**2) / (1 + rho)


def mu_fs_para_beta(beta, cov):
    return np.sqrt(1 + cov**2) * np.exp(beta * np.sqrt(np.log(1 + cov**2)))


def beta_de_mu_fs(mu, cov):
    return np.log(mu / np.sqrt(1 + cov**2)) / np.sqrt(np.log(1 + cov**2))


def test_cap8_fs_lognormal():
    e = POR_ID["cap8_fs_lognormal"]["esperado"]
    cq = cov_q(0.2, 0.07, 0.29)
    cf = np.hypot(0.2, cq)
    assert cq == pytest.approx(e["cov_Q"], rel=5e-3)
    assert cf == pytest.approx(e["cov_FS"], rel=5e-3)
    assert beta_de_mu_fs(2.5, cf) == pytest.approx(e["beta_muFS_2_5"], rel=5e-3)
    assert 1 / mu_fs_para_beta(3.0, cf) == pytest.approx(e["phi_R_beta_3"], rel=5e-3)


def test_prova_p2():
    e = POR_ID["prova_p2"]["esperado"]
    cf = np.hypot(0.30, 0.15)
    assert beta_de_mu_fs(2.0, cf) == pytest.approx(e["beta_muFS_2"], abs=0.01)
    assert 1.3 * 1.2 / 1.1 / mu_fs_para_beta(3.0, cf) == pytest.approx(e["phi_R_beta_3"], abs=0.002)


@pytest.mark.parametrize("cid", ["barros2010_sol1", "barros2010_sol2", "batista_rubatino_2022"])
def test_aoki_normal_lognormal(cid):
    c = POR_ID[cid]
    F, vR, vS = (c["entradas"][k] for k in ("FS", "vR", "vS"))
    bn = (1 - 1 / F) / np.sqrt(vR**2 + (vS / F) ** 2)
    bl = np.log(F * np.sqrt((1 + vS**2) / (1 + vR**2))) / np.sqrt(np.log((1 + vR**2) * (1 + vS**2)))
    assert bn == pytest.approx(c["esperado"]["beta_normal"], abs=c["tolerancia"]["beta"])
    assert bl == pytest.approx(c["esperado"]["beta_lognormal"], abs=c["tolerancia"]["beta"])
    if "publicado" in c:
        assert bn == pytest.approx(c["publicado"]["beta_normal"], abs=0.02)


def test_cap11_conjugadas():
    def post(m0, s0, s, dados):
        n, d = len(dados), np.mean(dados)
        m = (m0 * s**2 / n + d * s0**2) / (s**2 / n + s0**2)
        sd = np.sqrt(s0**2 * s**2 / n / (s**2 / n + s0**2))
        return m, sd

    e = POR_ID["cap11_1_coesao_conjugada"]["esperado"]
    m, sd = post(20, 3, 4, [15, 18, 21])
    assert (m, sd, np.hypot(sd, 4)) == pytest.approx((e["media_pos"], e["desvio_pos"], e["desvio_preditivo"]), abs=0.01)

    e = POR_ID["cap11_1_fogo"]["esperado"]
    m, sd = post(3.0, 0.6, 0.5, [2, 3])
    p = stats.norm.cdf((1 - m) / np.hypot(sd, 0.5))
    assert (m, sd, p) == pytest.approx((e["media_pos"], e["desvio_pos"], e["P_T_menor_1h"]), abs=0.005)


def test_cap11_3_estaca():
    c = POR_ID["cap11_3_estaca_provas_de_carga"]
    cq = cov_q(0.2, 0.07, 0.29)

    def fator(m_mu, s_mu):
        sy = np.hypot(s_mu, 0.2)
        mx = np.exp(m_mu + 0.5 * sy**2)
        cx = np.sqrt(np.exp(sy**2) - 1)
        return mx, cx, mx / mu_fs_para_beta(3.0, np.hypot(cx, cq))

    pr = c["esperado"]["priori"]
    assert fator(0.0, 0.15) == pytest.approx((pr["media_x"], pr["cov_x"], pr["phi_R"]), abs=0.003)
    d, n, s, s0 = np.mean(np.log([1.1, 0.9, 1.05])), 3, 0.2, 0.15
    m = d * s0**2 / (s**2 / n + s0**2)
    sd = np.sqrt(s0**2 * s**2 / n / (s**2 / n + s0**2))
    po = c["esperado"]["posteriori"]
    assert (m, sd) == pytest.approx((po["media_mu"], po["desvio_mu"]), abs=0.003)
    assert fator(m, sd) == pytest.approx((po["media_x"], po["cov_x"], po["phi_R"]), abs=0.003)
