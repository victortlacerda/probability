"""Testes da Fase 4: motor de cenários, modelos de fator de segurança (FS), fórmula do usuário e app."""
import json
import math
import threading

import numpy as np
import pytest
import yaml
from pathlib import Path
from scipy.stats import norm

from geotecnia import capacidade_estacas as ce
from geotecnia.modelos_fs import MODELOS
from geotecnia.muros import MODOS, fs_muro
from geotecnia.sapatas import GAMA_W, fs_sapata, sobrecarga_e_peso, tensao_ruptura
from geotecnia.taludes import fs_talude_infinito
from geotecnia.tubuloes import FUSTE, METODOS_TUBULAO, fs_tubulao
from nucleo import CONJUNTO, Cenario, Formula, Motor, Problema, Variavel, amostragem_importancia, form

CASOS = {c["id"]: c for c in yaml.safe_load(Path(__file__).with_name("casos_validacao.yaml").read_text(encoding="utf-8"))["casos"]}


# ---------- validação pedida no roteiro ----------
@pytest.mark.parametrize("a", [1.8, 1.1, 0.8, 0.0])
def test_linear_normal_bate_com_a_solucao_analitica(a):
    """FS = a + 0,2 R − 0,1 S com R e S normais: FS é normal, com média e desvio exatos."""
    m = Motor(lambda R, S: {"FS": a + .2 * R - .1 * S}, {"R": Variavel("normal", 10, .2), "S": Variavel("normal", 8, .3)}, {"FS": 1.5}, {("R", "S"): .3})
    s = m.simular()[0].saidas["FS"]
    mu, dp = a + 2 - .8, math.sqrt(.4 ** 2 + .24 ** 2 - 2 * .3 * .4 * .24)
    pf = norm.cdf((1 - mu) / dp)
    assert s.cv_pf <= .10
    assert abs(s.pf - pf) < 4 * s.cv_pf * pf
    assert s.media == pytest.approx(mu, abs=5 * dp / math.sqrt(len(s.amostra)))
    assert s.desvio == pytest.approx(dp, rel=.03)
    assert s.q05 == pytest.approx(mu - 1.6449 * dp, abs=.03)
    assert s.p_norma == pytest.approx(norm.cdf((1.5 - mu) / dp), abs=.02)
    assert s.metodo == ("Amostragem por importância" if a == 1.8 else "Monte Carlo")


def _sapata_curso(**k):
    c = CASOS["cap7_sapata_mc_is"]
    k = {"cv_alvo": .02, "n_max": 500_000, **k}
    # comprimento e carga escolhidos para dar q = 500 kPa; água profunda e método do curso
    return c, Motor(lambda c, phi: {"FS": fs_sapata(c, phi, 20, 20, 99, 2, 1, .5, 1000, 0, "Curso (Brinch Hansen)")["FS"]},
                    {"c": Variavel("normal", 20, .25), "phi": Variavel("normal", 30, .2)}, {"FS": 3.0}, {("c", "phi"): -.5}, **k)


def test_capitulo_7_4_sapata():
    c, m = _sapata_curso()
    s = m.simular()[0].saidas["FS"]
    assert s.ic[0] <= c["esperado"]["pf"] <= s.ic[1]
    # o slide usou 1.000 simulações: 5,70% com CV de 12,9%
    assert abs(s.pf - c["slide"]["pf_mc_n1000"]) < 2 * .129 * .057


def test_capitulo_7_5_sapata_por_importancia():
    c, m = _sapata_curso()
    p = Problema(lambda **k: m.funcao(**k)["FS"], m.entradas, m.correlacao, limite=1)
    r = form(p)
    assert r.beta == pytest.approx(c["esperado"]["beta_form"], abs=.002)
    assert r.x_estrela["c"] == pytest.approx(21.74, abs=.05) and r.x_estrela["phi"] == pytest.approx(21.04, abs=.05)
    i = amostragem_importancia(p, 40_000, r.u_estrela, rng=1)
    assert i.pf == pytest.approx(.0594, rel=.03)


def test_produto_do_curso():
    """g = x1 x2 − x3, capítulo 7: pf de 0,425 na conferência com 2 milhões de simulações."""
    c = next(v for k, v in CASOS.items() if "x1*x2" in str(v.get("g", "")).replace(" ", "") and "x3" in str(v.get("g", "")))
    v = {k: Variavel({"N": "normal"}.get(d["dist"], d["dist"]), d["media"], desvio=d["desvio"]) for k, d in c["variaveis"].items()}
    cor = {tuple(k.split("-")): r for k, r in (c.get("correlacao") or {}).items()}
    s = Motor(lambda **x: {"FS": x["x1"] * x["x2"] - x["x3"] + 1}, v, {"FS": None}, cor, cv_alvo=.01).simular()[0].saidas["FS"]
    assert s.pf == pytest.approx(.425, abs=.01)


# ---------- motor ----------
def _rs(**k):
    return Motor(lambda R, S, T: {"FS": R / (S + T)}, {"R": Variavel("lognormal", 1200, .2), "S": Variavel("normal", 500, .1), "T": 0.0}, {"FS": 2.0}, {("R", "S"): .4}, **k)


def test_cenarios_usam_os_mesmos_sorteios():
    base, igual, fixo, media, novo = _rs().simular([
        Cenario("neutro", [("R", "vezes", 1)]), Cenario("fixo", [("S", "fixar", 500)]), Cenario("média", [("R", "vezes", .5)]), Cenario("fixa que varia", [("T", "media", 10)])])
    np.testing.assert_array_equal(base.saidas["FS"].amostra[:10_000], igual.saidas["FS"].amostra[:10_000])
    np.testing.assert_allclose(base.X["R"][:10_000], fixo.X["R"][:10_000], rtol=1e-9)  # fixar S não mexe em R, mesmo correlacionado
    np.testing.assert_allclose(base.X["R"][:10_000] / 2, media.X["R"][:10_000], rtol=1e-9)
    np.testing.assert_allclose(base.X["S"][:10_000], media.X["S"][:10_000], rtol=1e-9)
    assert "S" not in fixo.X and novo.saidas["FS"].fs_medios == pytest.approx(1200 / 510)
    a = _rs().simular()[0].saidas["FS"]
    assert a.pf == base.saidas["FS"].pf  # semente reproduz
    assert _rs(semente=7).simular()[0].saidas["FS"].pf != a.pf


def test_correlacao_pedida_aparece_na_amostra():
    r = _rs(n_inicial=100_000).simular()[0]
    assert np.corrcoef(r.X["R"], r.X["S"])[0, 1] == pytest.approx(.4, abs=.01)


def test_conjunto_fica_entre_os_limites_da_serie():
    m = Motor(lambda A, B: {"a": A, "b": B}, {"A": Variavel("normal", 1.8, .2), "B": Variavel("normal", 1.7, .2)}, {"a": 1.5, "b": 1.5}, cv_alvo=.03)
    s = m.simular()[0].saidas
    pa, pb = norm.cdf(-.8 / .36), norm.cdf(-.7 / .34)
    assert s[CONJUNTO].pf == pytest.approx(pa + pb - pa * pb, rel=.12)
    na, nb = norm.cdf(-.3 / .36), norm.cdf(-.2 / .34)
    assert s[CONJUNTO].p_norma == pytest.approx(na + nb - na * nb, abs=.01)


def test_conjunto_raro_usa_os_dois_pontos_de_projeto():
    m = Motor(lambda A, B: {"a": A, "b": B}, {"A": Variavel("normal", 2, .11), "B": Variavel("normal", 2, .11)}, {"a": None, "b": None})
    s = m.simular()[0].saidas[CONJUNTO]
    assert s.metodo == "Amostragem por importância"
    assert s.pf == pytest.approx(2 * norm.cdf(-1 / .22), rel=.1)


def test_tornado_e_postos():
    s = _rs().simular()[0].saidas["FS"]
    k, a, b = s.tornado[0]
    q = Variavel("lognormal", 1200, .2).ppf([.1, .9]) / 500
    assert k == "R" and (a, b) == pytest.approx(tuple(q))
    assert s.postos["R"] > .8


def test_avisos_e_erros_do_motor():
    with pytest.raises(ValueError, match="variável aleatória"):
        Motor(lambda R: {"FS": R}, {"R": 2.0}, {"FS": 1}).simular()
    with np.errstate(invalid="ignore"), pytest.raises(ValueError, match="não pôde ser calculado"):
        Motor(lambda R: {"FS": np.sqrt(R - 100)}, {"R": Variavel("normal", 100, .1)}, {"FS": 1}).simular()
    r = Motor(lambda R: {"FS": R}, {"R": Variavel("normal", 1, 1)}, {"FS": 1}, limites={"R": (0, None)}).simular()[0]
    assert r.cortes["R"] == pytest.approx(norm.cdf(-1), abs=.02) and r.X["R"].min() == 0


# ---------- modelos ----------
def test_fatores_de_capacidade_de_carga_tabelados():
    v = tensao_ruptura(0, 26, 0, 0, 1, 1, 0, "Vesić")
    assert (v["Nc"], v["Nq"], v["Ng"]) == pytest.approx((22.25, 11.85, 12.54), abs=.01)
    z = tensao_ruptura(0, 0, 0, 0, 1, 1, 0, "Vesić")
    assert (z["Nc"], z["Nq"]) == pytest.approx((5.14, 1), abs=.01)
    w = tensao_ruptura(0, 30, 0, 0, 1, 1, 0, "Terzaghi")
    assert (w["Nc"], w["Nq"]) == pytest.approx((37.16, 22.46), abs=.02) and w["Ng"] == pytest.approx(19.7, rel=.05)
    assert tensao_ruptura(0, 0, 0, 0, 1, 1, 0, "Terzaghi")["Nc"] == pytest.approx(5.71, abs=.01)
    assert tensao_ruptura(0, 30, 0, 0, 1, 1, 0, "Meyerhof")["Ng"] == pytest.approx(15.67, abs=.01)


def test_sapata_do_curso_e_nivel_dagua():
    for (c, f), qu in {(10, 33): 1233.92, (10, 27): 595.18, (6, 33): 1079.37, (6, 27): 499.41}.items():
        assert tensao_ruptura(c, f, 10, 20, 2, 2, .5, "Curso (Brinch Hansen)")["qu"] == pytest.approx(qu, abs=.02)
    q, g = sobrecarga_e_peso(2, 3, np.array([0, 1, 2, 3.5, 5, 9]), 18, 20)
    s = 20 - GAMA_W
    assert q == pytest.approx([2 * s, 18 + s, 36, 36, 36, 36]) and g == pytest.approx([s, s, s, (s + 18) / 2, 18, 18])


def test_muro_contra_conta_independente():
    """Muro com água, refeito por integração numérica dos empuxos e fatias de peso."""
    v = dict(H=5, B=3.5, bp=.8, bt=.3, bb=.5, hb=.5, D=1, gama_c=25, gama1=18, gama1_sat=20, phi1=30, q=12, hw=2, c2=8, phi2=28, gama2=17, kd=2 / 3, kc=.5)
    r = fs_muro(**v)
    y = np.linspace(0, 5, 200_001)  # altura a partir da base
    sv = 12 + np.where(y > 2, 18 * (5 - y), 18 * 3 + (20 - GAMA_W) * (2 - y))
    p = sv / 3 + GAMA_W * np.maximum(2 - y, 0)  # Ka = 1/3
    E, M = np.trapezoid(p, y), np.trapezoid(p * y, y)
    x = (np.arange(350_000) + .5) * 3.5 / 350_000
    # altura de concreto em cada fatia: base + face frontal inclinada + trecho retangular
    fuste = np.where((x > .8) & (x < 1), (x - .8) / .2 * 4.5, np.where((x >= 1) & (x < 1.3), 4.5, 0))
    peso = 25 * (.5 + fuste) + np.where(x > 1.3, 18 * 3 + 20 * 1.5, 0)
    dx = x[1] - x[0]
    W, Me = peso.sum() * dx, (peso * x).sum() * dx
    u = GAMA_W * 2 * x / 3.5
    U, Mu = u.sum() * dx, (u * x).sum() * dx
    assert r["Eh"] == pytest.approx(E, rel=1e-5) and r["W"] == pytest.approx(W, rel=1e-4)
    assert r[MODOS[0]] == pytest.approx(Me / (M + Mu), rel=1e-4)
    assert r[MODOS[1]] == pytest.approx(((W - U) * math.tan(math.radians(2 / 3 * 28)) + .5 * 8 * 3.5) / E, rel=1e-4)
    V = W - U + 12 * 2.2
    e = 3.5 / 2 - (Me + 12 * 2.2 * 2.4 - M - Mu) / V
    B_, t = 3.5 - 2 * abs(e), math.tan(math.radians(28))
    Nq = math.exp(math.pi * t) * math.tan(math.radians(59)) ** 2
    Nc, b = (Nq - 1) / t, 1 - E / (V + B_ * 8 / t)
    qu = 8 * Nc * (b ** 2 - (1 - b ** 2) / (Nc * t)) + 17 * Nq * b ** 2 + .5 * 17 * B_ * 2 * (Nq + 1) * t * b ** 3
    assert r[MODOS[2]] == pytest.approx(qu * B_ / V, rel=1e-3)
    assert fs_muro(**{**v, "passivo": "considerar inteiro"})[MODOS[1]] > r[MODOS[1]]
    with pytest.raises(ValueError, match="Geometria"):
        fs_muro(**{**v, "B": 1.0})


def test_talude_infinito():
    i = math.radians(30)
    seco = fs_talude_infinito(8, 28, 19, 20, 4, 30, 0)["FS"]
    assert seco == pytest.approx(8 / (19 * 4 * math.sin(i) * math.cos(i)) + math.tan(math.radians(28)) / math.tan(i))
    # areia saturada com percolação paralela: FS = (γ'/γsat)·tan φ/tan i
    assert fs_talude_infinito(0, 30, 18, 20, 3, 20, 1)["FS"] == pytest.approx((20 - GAMA_W) / 20 * math.tan(i) / math.tan(math.radians(20)))


@pytest.mark.parametrize("metodo", ce.METODOS)
@pytest.mark.parametrize("tipo", ["hélice contínua", "pré-moldada", "raiz"])
def test_estaca_parametrica_igual_a_da_fase_3(metodo, tipo):
    """Terreno homogêneo: valores médios têm de dar o mesmo que a sondagem metro a metro."""
    est = ce.Estaca(tipo, .4)
    s = ce.Sondagem("F", 0, 0, 0, np.arange(1, 21), np.full(20, 15), ["silte arenoso"] * 20)
    r = ce.capacidade(s, est, metodo, 0, 12)
    q = ce.capacidade_parametrica(est, metodo, [(15, 5, "silte arenoso"), (15, 7, "silte arenoso")], 15, "silte arenoso")
    assert (q["Rl"], q["Rp"]) == pytest.approx((r.lateral, r.ponta))


def test_tubulao():
    r = fs_tubulao(2, 8, 1000, 300, N=15)
    assert r["FS"] == pytest.approx(1500 * math.pi / 1300)
    assert fs_tubulao(2, 8, 1000, 300, N=40)["sr"] == 1800  # N limitado a 18
    f = fs_tubulao(2, 8, 1000, 300, N=15, Df=.8, fs=25, Lf=5, fuste=FUSTE[1])
    assert f["FS"] == pytest.approx((1500 * math.pi + math.pi * .8 * 5 * 25) / (1300 + 25 * math.pi * .16 * 8))


@pytest.mark.parametrize("chave", MODELOS)
def test_cv_nulo_da_o_valor_deterministico(chave):
    m = MODELOS[chave]
    o = m.opcoes_padrao()
    ent = {e.chave: float(e.media) for e in m.ativas(o)}
    k = next(e.chave for e in m.ativas(o) if e.cv)
    det = m.calcular(ent, o)
    s = Motor(lambda **v: m.calcular(v, o), {**ent, k: Variavel("normal", ent[k], 1e-9)}, {n: v for n, v, _ in m.saidas}).simular()[0].saidas
    for n, *_ in m.saidas:
        assert s[n].media == pytest.approx(float(det[n]), rel=1e-6) and s[n].desvio < 1e-6


# ---------- fórmula do usuário ----------
def test_formula():
    f = Formula("Nq = exp(pi*tan(rad(phi))) * tan(rad(45 + phi/2))^2\nmax(Nq; 0,5; se(phi > 10; 1; 2))")
    assert f.variaveis == ["phi"] and float(f(phi=30)) == pytest.approx(18.40, abs=.01)
    assert f(phi=np.array([0., 30.])).shape == (2,)


@pytest.mark.parametrize("ruim", ["", "1 + 2", "__import__('os').system('ls')", "x.__class__", "[a for a in b]", "x[0]", "lambda x: x", "open(a)", "a = b\nc = a\nd", "x +", "0,5 * x", "'a' * x",
                                  "max(1,5)*max(x)", "import os", "sen = x\nsen", "a + b\na * 2", "a = a + 1\na", "x if y else z", "(" * 300 + "x" + ")" * 300])
def test_formula_recusa(ruim):
    if ruim == "a = b\nc = a\nd":
        assert Formula(ruim).variaveis == ["b", "d"]
        return
    with pytest.raises(ValueError):
        Formula(ruim)


# ---------- app ----------
def _ex(chave, **k):
    from apps.cenarios_mc import analise as A
    return A, {**A.exemplo(chave), **k}


VARIANTES = [("sapata", {"opcoes": {"metodo": m, "ruptura": r}}) for m, r in (("Vesić", "geral"), ("Terzaghi", "local"), ("Meyerhof", "geral"), ("Curso (Brinch Hansen)", "geral"))] + [
    ("estaca", {"opcoes": {"metodo": m}}) for m in ce.METODOS] + [
    ("tubulao", {"opcoes": {"metodo": m, "fuste": f}}) for m, f in zip(METODOS_TUBULAO, FUSTE)] + [
    ("muro", {}), ("muro", {"opcoes": {"passivo": "considerar metade"}}), ("talude", {}), ("propria", {}), ("propria", {"correlacao": [["qp", "fs", "0,3"]], "cenarios": []})]


@pytest.mark.parametrize("chave,extra", VARIANTES)
def test_memoria_nos_tres_formatos(chave, extra, tmp_path):
    from apps.cenarios_mc.memoria import montar
    from relatorio import gerar
    A, p = _ex(chave, **extra)
    c = A.analisar(p)
    doc = montar(c)
    arqs = gerar(doc, tmp_path)
    assert arqs["pdf"].read_bytes()[:5] == b"%PDF-" and arqs["docx"].read_bytes()[:2] == b"PK"
    txt = " ".join(str(b[1:]) for b in doc.blocos if b[0] != "img")
    assert "Passo 6" in txt and "nan" not in txt and "inf" not in txt.replace("inform", "").replace("influ", "").replace("infin", "").replace("infer", "")
    citados = " ".join(str(b) for b in doc.blocos if b[0] in ("p", "tab")).lower()
    for r in doc.refs:  # toda referência é citada no texto
        autor = {"associação brasileira de normas técnicas": "abnt"}.get(r.split(",")[0].split(".")[0].split(";")[0].lower(), r.split(",")[0].split(".")[0].lower())
        assert autor in citados, autor


def test_primeira_simulacao_da_memoria_confere():
    """O FS da primeira simulação sai dos valores mostrados na tabela da memória."""
    A, p = _ex("muro")
    c = A.analisar(p)
    r = c.resultados[0]
    v = {**{k: x for k, x in c.base.items() if not isinstance(x, Variavel)}, **{k: float(x[0]) for k, x in r.X.items()}}
    d = c.modelo.calcular(v, c.opcoes)
    for s in c.fs_min:
        assert float(d[s]) == pytest.approx(r.saidas[s].amostra[0])


def test_json_repete_e_csv_abre():
    A, p = _ex("estaca")
    c = A.analisar(p)
    d = A.analisar(json.loads(A.configuracao(c)))
    assert [r.saidas[c.principal].pf for r in c.resultados] == [r.saidas[c.principal].pf for r in d.resultados]
    linhas = A.amostras_csv(c, 0).decode("utf-8-sig").splitlines()
    assert linhas[0].startswith("simulacao;N1;") and len(linhas) == min(c.resultados[0].n, A.CSV_MAX) + 1
    ult = [float(x.replace(",", ".")) for x in linhas[1].split(";")]
    assert ult[-1] == pytest.approx(c.resultados[0].saidas[c.principal].amostra[0], rel=1e-4)
    assert len(A.resumo_csv(c).decode("utf-8-sig").splitlines()) == len(c.resultados) + 1


@pytest.mark.parametrize("muda,msg", [
    ({"entradas": {"c": {"tipo": "lognormal", "media": "x", "cv": ".3"}}}, "valor inválido"), ({"entradas": {"c": {"tipo": "lognormal", "media": 10, "cv": 30}}}, "decimal"),
    ({"entradas": {"phi": {"tipo": "fixo", "media": 70}}}, "fora do intervalo"), ({"correlacao": [["c", "phi", -1]]}, "entre -1 e 1"),
    ({"cenarios": [{"nome": "A", "mudancas": [["D", "vezes", 1]]}] * 2}, "dois cenários"), ({"cenarios": [{"nome": "A", "mudancas": [["B", "fixar", 0]]}]}, "fora do intervalo"),
    ({"n_inicial": 10}, "1.000"), ({"modelo": "x"}, "Modelo"), ({"cenarios": [{"nome": "A", "mudancas": [["zw", "cv", .1]]}]}, "valor fixo")])
def test_erros_em_portugues(muda, msg):
    A, p = _ex("sapata")
    with pytest.raises(ValueError, match=msg):
        A.analisar({**p, **muda})


def test_dados_medidos_e_importacao():
    A, _ = _ex("sapata")
    v = Variavel("lognormal", 15, .3).amostrar(40, rng=1)
    r = A.ajustar_dados({"valores": "\n".join(f"{x:.2f}".replace(".", ",") for x in v)})
    assert r["n"] == 40 and r["tipo"] == "lognormal" and r["media"] == pytest.approx(v.mean(), abs=.01)
    i = A.importar_variaveis({"conteudo": "variavel;media;cv;distribuicao\nc;12,5;0,25;lognormal\nD;1,5;0;\n"})["entradas"]
    assert i["c"] == {"tipo": "lognormal", "media": 12.5, "cv": .25} and i["D"]["tipo"] == "fixo"
    with pytest.raises(ValueError, match="colunas"):
        A.importar_variaveis({"conteudo": "a;b\n1;2\n"})


def test_servidor(tmp_path, monkeypatch):
    from test_fase3_aoki import _pedir

    from apps.cenarios_mc import servidor as S
    monkeypatch.setattr(S, "RESULTADOS", tmp_path)
    s = S.Servidor(("127.0.0.1", 0), S.Tratador)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    u = f"http://127.0.0.1:{s.server_address[1]}"
    try:
        assert all(_pedir(u + c)[0] == 200 for c in ("/", "/static/estilo.css", "/static/cenarios.css", "/static/app.js"))
        esq = json.loads(_pedir(u + "/api/esquema")[1])
        for m in esq["modelos"]:
            cod, r = _pedir(u + "/api/calcular", {"projeto": m["exemplo"], "cenario": 1})
            assert cod == 200 and len(json.loads(r)["vista"]["comparacao"]) >= 3
        cod, r = _pedir(u + "/api/exportar", {"projeto": m["exemplo"], "tipo": "dados"})
        assert cod == 200 and len(list(tmp_path.rglob("amostras_*.csv"))) == 3
        cod, r = _pedir(u + "/api/formula", {"formula": "open(a)"})
        assert cod == 400 and "desconhecida" in json.loads(r)["erro"]
        assert _pedir(u + "/api/calcular", {}, Origin="http://site-estranho.com")[0] == 403
        assert _pedir(u + "/static/../servidor.py")[0] == 404
    finally:
        s.shutdown()
