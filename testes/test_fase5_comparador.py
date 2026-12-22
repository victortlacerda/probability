"""Testes da Fase 5: comparador, invariância, fatores parciais, app e caderno dos capítulos 4 e 5."""
import json
import threading
from pathlib import Path

import numpy as np
import pytest
import yaml
from scipy import optimize, stats

from geotecnia.exemplos_curso import EXEMPLOS
from nucleo import CONJUNTO, Problema, Variavel, comparar, comparar_formas, fatores_parciais, form, fosm, pf_exata_R_S, superficie_2d

RAIZ = Path(__file__).parents[1]
CASOS = {c["id"]: c for c in yaml.safe_load(Path(__file__).with_name("casos_validacao.yaml").read_text(encoding="utf-8"))["casos"]}


# ---------- validação pedida no roteiro: capítulos 4 e 5 ----------
@pytest.mark.parametrize("chave", list(EXEMPLOS))
def test_exemplos_do_curso(chave):
    e = EXEMPLOS[chave]
    c = comparar(e.problema())
    for k, b in e.conferido.items():
        assert c[k].beta == pytest.approx(b, abs=.002), k
    assert c.form.convergiu and c.referencia_confiavel
    # o ponto de projeto é o mínimo: confere com um otimizador independente
    p = e.problema()
    r = optimize.minimize(lambda u: u @ u, c.form.u_estrela + .1, constraints={"type": "eq", "fun": lambda u: p.G_u(u[None])[0]}, method="SLSQP", options={"ftol": 1e-12, "maxiter": 500})
    assert np.sqrt(r.fun) == pytest.approx(c["form"].beta, abs=2e-3)


@pytest.mark.parametrize("chave,caso", [("cap4_1_correlacionado", "cap4_1_linear_correlacionado"), ("cap4_2_polinomio", "cap4_2_polinomio"), ("cap4_sapata", "cap4_2_sapata_fosm"),
                                        ("cap5_3_exponencial", "cap5_3_exponencial"), ("cap5_4_sapata", "cap5_4_sapata_lognormal"), ("cap5_4_estaca", "cap5_4_estaca_lognormal"), ("cap9_fatores", "cap9_fatores_parciais")])
def test_catalogo_igual_aos_casos_da_fase_0(chave, caso):
    e, c = EXEMPLOS[chave], CASOS[caso]
    assert {k: (v["dist"], v["media"], v["desvio"]) for k, v in c["variaveis"].items()} == {k: tuple(v) for k, v in e.variaveis.items()}
    assert {frozenset(k.split("-")): r for k, r in c.get("correlacao", {}).items()} == {frozenset(k): r for k, r in e.correlacao.items()}


def test_invariancia_do_capitulo_5():
    c = CASOS["cap5_1_invariancia"]
    v = {k: Variavel(x["dist"], x["media"], desvio=x["desvio"]) for k, x in c["variaveis"].items()}
    f = comparar_formas(v, {"R - S": lambda R, S: R - S, "R/S - 1": lambda R, S: R / S - 1, "ln": lambda R, S: np.log(R) - np.log(S)})
    e, tol = c["esperado"], c["tolerancia"]["beta"]
    assert [x.fosm for x in f] == pytest.approx([e["fosm_R_menos_S"], e["fosm_R_sobre_S_menos_1"], e["fosm_lnR_menos_lnS"]], abs=tol)
    assert [x.form for x in f] == pytest.approx([e["form_qualquer_forma"]] * 3, abs=tol)
    assert max(x.form for x in f) - min(x.form for x in f) < 1e-4
    assert -stats.norm.ppf(pf_exata_R_S(v["R"], v["S"])) == pytest.approx(f[0].form, abs=1e-4)


def test_fatores_parciais_do_capitulo_9():
    c, e = CASOS["cap9_fatores_parciais"], EXEMPLOS["cap9_fatores"]
    p = e.problema()
    f = {x.nome: x for x in fatores_parciais(p, form(p), e.nominais)}
    for k, g in c["esperado"]["gama"].items():
        assert f[k].fator == pytest.approx(g, abs=c["tolerancia"]["gama"])
    assert {k for k, x in f.items() if x.papel == "resistência"} == {"RS", "RT"}
    assert e.g(**{k: x.fator * x.nominal for k, x in f.items()}) == pytest.approx(0, abs=.01)


# ---------- comparador ----------
def test_parcelas_somam_o_erro_e_o_custo_e_o_esperado():
    c = comparar(EXEMPLOS["cap5_4_estaca"].problema())
    q = c.parcelas
    assert q["linearizacao"] + q["distribuicao"] + q["curvatura"] == pytest.approx(c["fosm"].erro_beta)
    assert abs(q["linearizacao"]) < 1e-6  # função linear: o erro é só da distribuição e da curvatura
    assert c["fosm"].n_avaliacoes == 9 and c["pem"].n_avaliacoes == 16
    assert not c["fosm"].suficiente and c["form"].suficiente
    assert "FORM" in c.tabela()


def test_falha_rara_usa_importancia():
    R, S = Variavel("normal", 10, .1), Variavel("normal", 4, .1)
    c = comparar(Problema(lambda R, S: R - S, {"R": R, "S": S}))
    exato = 6 / np.hypot(1, .4)
    assert c.referencia is not c.monte_carlo and c.referencia.beta == pytest.approx(exato, abs=.02)
    assert c.ic_beta[0] < exato < c.ic_beta[1] or abs(c.referencia.beta - exato) < .01


def test_ponto_mais_proximo_e_achado_quando_o_algoritmo_para_no_errado():
    """Duas superfícies: a de trás está mais perto da origem que a primeira encontrada."""
    n = {"a": Variavel("normal", 0, desvio=1), "b": Variavel("normal", 0, desvio=1)}
    p = Problema(lambda a, b: np.minimum(3 - a, 2 * (2 + b)), n)
    assert form(p).beta == pytest.approx(3)     # sozinho, para na superfície errada
    c = comparar(p)
    assert c["form"].beta == pytest.approx(2) and any("refeita" in a for a in c.avisos)
    assert c.referencia.pf == pytest.approx(1 - stats.norm.cdf(3) * stats.norm.cdf(2), rel=.08)


def test_algoritmo_passa_para_o_melhorado():
    from apps.comparador import analise as A
    c = A.analisar({**A.projeto_do_modelo("sapata"), "algoritmo": "hlrf"})
    assert c.r.form.convergiu and c.r.form.algoritmo == "ihlrf" and any("melhorada" in a for a in c.avisos)


def test_muitas_variaveis_pula_o_pem():
    v = {f"x{i}": Variavel("normal", 1, .1) for i in range(13)}
    c = comparar(Problema(lambda **k: sum(k.values()) - 12, v))
    assert c.pem is None and "8192" in c["pem"].aviso and c["form"].suficiente


def test_funcao_invalida_avisa():
    with pytest.raises(ValueError, match="não pôde ser calculada"):
        comparar(Problema(lambda x: np.log(x) + 1, {"x": Variavel("normal", 1, .5)}))


def test_trilha_do_hlrf_segue_a_formula():
    p = EXEMPLOS["cap5_3_exponencial"].problema()
    r = form(p, metodo="hlrf")
    for u, G, g, prox in zip(r.historico_u, r.historico_G, r.historico_grad, r.historico_u[1:]):
        assert (g @ u - G) / (g @ g) * g == pytest.approx(prox, abs=1e-9)
    s = superficie_2d(p, alcance=3, n=5)
    assert s["G"][2, 2] == pytest.approx(r.historico_G[0])


# ---------- app ----------
def _curso(k="cap4_sapata", **m):
    from apps.comparador import analise as A
    return A, {**A.projeto_do_curso(k), **m}


def test_tela_mostra_a_conferencia_so_no_exemplo_intacto():
    A, p = _curso()
    d = A.para_tela(A.analisar(p))
    json.dumps(d)
    assert [x[2] == x[3] for x in d["curso"]["linhas"]] == [True, True] and d["formas"]
    p["entradas"]["c"]["media"] = 9
    assert A.para_tela(A.analisar(p))["curso"] is None


def test_todos_os_modelos_da_fase_4():
    from apps.comparador import analise as A
    from geotecnia.modelos_fs import MODELOS
    for k in MODELOS:
        c = A.analisar(A.projeto_do_modelo(k))
        assert c.r["form"].beta == pytest.approx(c.r.referencia.beta, abs=.12), k
        assert sum(c.pesos.values()) == pytest.approx(1) and c.g_projeto == pytest.approx(1, abs=1e-3), k
        assert abs(max(x.form for x in c.formas) - min(x.form for x in c.formas)) < 1e-3, k
        d = A.plano(c)
        assert d["corte"] == (len(c.aleatorias) > 2) and d["raio"] <= abs(d["beta"]) + 1e-6
    c = A.analisar({**A.projeto_do_modelo("muro"), "verificacao": "Tombamento"})
    assert c.verificacao == "Tombamento" and c.verificacao != CONJUNTO


def test_abre_projeto_da_fase_4():
    from apps.cenarios_mc.analise import analisar as a4, configuracao, exemplo
    from apps.comparador import analise as A
    c4 = a4(exemplo("propria"))
    c = A.analisar(json.loads(configuracao(c4)))
    s = c4.resultados[0].saidas[c4.principal]
    assert c.e_fs and abs(c.r.referencia.pf / s.pf - 1) < 4 * np.hypot(s.cv_pf, c.r.referencia.cv_pf)


@pytest.mark.parametrize("fonte", ["cap4_sapata", "cap5_3_exponencial", "cap9_fatores", "estaca", "muro", "propria"])
def test_memoria_nos_tres_formatos(fonte, tmp_path):
    from apps.comparador import analise as A
    from apps.comparador.memoria import montar
    from relatorio import gerar
    p = A.projeto_do_curso(fonte) if fonte in EXEMPLOS else A.projeto_proprio() if fonte == "propria" else A.projeto_do_modelo(fonte)
    doc = montar(A.analisar(p))
    arqs = gerar(doc, tmp_path)
    assert arqs["pdf"].read_bytes()[:5] == b"%PDF-" and arqs["docx"].read_bytes()[:2] == b"PK"
    txt = " ".join(str(b[1:]) for b in doc.blocos if b[0] != "img")
    assert "Passo 5" in txt and "nan" not in txt.replace("mudan", "")
    citados = " ".join(str(b) for b in doc.blocos if b[0] in ("p", "tab")).lower()
    for r in doc.refs:
        assert r.split(",")[0].lower() in citados, r


def test_exportacoes():
    A, p = _curso("cap9_fatores")
    c = A.analisar(p)
    from apps.comparador.figuras import animacao
    assert animacao(A.plano(c), dpi=40)[:4] == b"GIF8"
    linhas = A.resultados_csv(c).decode("utf-8-sig").splitlines()
    assert linhas[0].startswith("metodo;beta") and len(linhas) == 5 + 1 + 1 + 4
    d = A.analisar(json.loads(A.configuracao(c)))
    assert d.r.referencia.pf == c.r.referencia.pf


@pytest.mark.parametrize("muda,msg", [
    ({"formula": "a +"}, "Não entendi"), ({"tolerancia": "x"}, "valor inválido"), ({"tolerancia": 3}, "0,005"), ({"correlacao": [["c", "phi", 1]]}, "entre -1 e 1"),
    ({"tipo_g": "z"}, "margem"), ({"modelo": "x"}, "Modelo"), ({"nominais": {"c": -1}}, "positivo"), ({"demo": {"R": {"tipo": "fixo", "media": 1}}}, "demonstração")])
def test_erros_em_portugues(muda, msg):
    A, p = _curso()
    with pytest.raises(ValueError, match=msg):
        A.analisar({**p, **muda})


def test_textos():
    from apps.comparador import analise as A
    assert A.erro_pf_texto(.077) == "+7,7%" and A.erro_pf_texto(9) == "10 vezes maior" and A.erro_pf_texto(-.9) == "10 vezes menor"
    assert A.duracao(.5) == "30 s" and A.duracao(25) == "25 min" and A.duracao(600) == "10,0 h"


def test_servidor(tmp_path, monkeypatch):
    from test_fase3_aoki import _pedir

    from apps.comparador import servidor as S
    monkeypatch.setattr(S, "RESULTADOS", tmp_path)
    s = S.Servidor(("127.0.0.1", 0), S.Tratador)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    u = f"http://127.0.0.1:{s.server_address[1]}"
    try:
        assert all(_pedir(u + c)[0] == 200 for c in ("/", "/static/estilo.css", "/static/comparador.css", "/static/app.js"))
        esq = json.loads(_pedir(u + "/api/esquema")[1])
        assert len(esq["exemplos"]) == len(EXEMPLOS)
        p = esq["modelos"][-1]["projeto"]
        cod, r = _pedir(u + "/api/calcular", {"projeto": p})
        assert cod == 200 and json.loads(r)["plano"]["corte"]
        a, b = json.loads(r)["variaveis"][2][0], json.loads(r)["variaveis"][0][0]
        assert json.loads(_pedir(u + "/api/plano", {"projeto": p, "a": a, "b": b})[1])["par"] == [a, b]
        for t in ("dados", "animacao", "memoria"):
            assert _pedir(u + "/api/exportar", {"projeto": p, "tipo": t})[0] == 200
        assert {x.suffix for x in tmp_path.rglob("*.*")} == {".csv", ".json", ".gif", ".pdf", ".docx", ".html"}
    finally:
        s.shutdown()


# ---------- caderno ----------
def test_caderno_roda_sem_erro(monkeypatch, capsys):
    """Executa as células em ordem, sem precisar do Jupyter, e confere os valores do curso."""
    import matplotlib
    matplotlib.use("Agg")
    monkeypatch.chdir(RAIZ)
    nb = json.loads((RAIZ / "cadernos" / "capitulos_4_e_5.ipynb").read_text(encoding="utf-8"))
    ns = {}
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            assert not any(o["output_type"] == "error" for o in c["outputs"])
            exec("".join(c["source"]), ns)
    saida = capsys.readouterr().out
    for v in ("β = 0.866", "β = 0.964", "β = 1.211", "β = 2.691", "β = 3.641", "β = 1.234 (slide", "β = 2.858 (slide"):
        assert v in saida, v
