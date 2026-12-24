"""Cálculos das cinco obras simuladas. Tudo é fictício: terreno, cargas, ensaios e custos.

Cada função devolve um dicionário com os resultados usados nos artigos. Nenhuma estatística é escrita aqui: tudo vem de
``nucleo`` e ``geotecnia``.
"""
from __future__ import annotations

import functools
import json
import math
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq

from geotecnia import bloco_sistema as BS
from geotecnia import cortinas as CT
from geotecnia import estaqueamento as EQ
from geotecnia import modelos_fs as MF
from geotecnia import projeto_inverso as PI
from geotecnia.automacao_taludes import caso_homogeneo, fs_dos_casos
from geotecnia.bishop import TaludeBishop
from geotecnia.capacidade_estacas import METODOS, Estaca, Sondagem, SondagemCurta, capacidade
from geotecnia.taludes import fs_talude_infinito
from nucleo import (EstudoRSM, Problema, Variavel, ajustar, beta_de_pf, decompor_fs, form, fs_para_beta, monte_carlo, superficie_resposta)
from nucleo.cenarios import CONJUNTO, Cenario, Motor
from nucleo.comparador import comparar, comparar_formas, fatores_parciais
from nucleo.inverso import conferir, custo_esperado, menor_que_atende
from nucleo.sistemas import correlacao_modos, serie

DADOS = Path(__file__).parents[2] / "dados" / "obras_simuladas"
ALVOS = (2.33, 3.09, 3.8)
SEMENTE = 2026


# ------------------------------------------------------------------ peças comuns
def ensaios(verdade: dict, n: int, semente: int, rho=None, casas=1) -> dict:
    """Ensaios simulados: sorteia ``n`` corpos de prova do terreno verdadeiro e ajusta normal e lognormal."""
    p = Problema(lambda **k: 0.0, verdade, rho)
    X = np.round(p.nataf.u_para_x(np.random.default_rng(semente).standard_normal((n, len(verdade)))), casas)
    out = {}
    for i, k in enumerate(verdade):
        x = X[:, i]
        out[k] = {"dados": x, "media": float(x.mean()), "cv": float(x.std(ddof=1) / x.mean()),
                  "ajuste": {r.tipo: r for r in ajustar(x, ["normal", "lognormal"], bootstrap=300, semente=1)}}
    if rho:
        (a, b), = rho
        out["rho"] = float(np.corrcoef(out[a]["dados"], out[b]["dados"])[0, 1])
    return out


def superficie(problema, tol=.02, **k):
    """Superfície de resposta. Se a primeira rodada não alcança a ruptura, o planejamento é refeito mais aberto."""
    # o polinômio é ajustado a ln FS, que é mais próximo de um plano; a linha de ruptura é a mesma
    g, lim = problema.g.g, problema.limite
    if lim > 0:
        problema = Problema(lambda **v: np.log(np.maximum(g(**v), .05) / lim), problema.variaveis, problema.R, 0.0, problema.g.vetorizada)
    for passo in (1.0, 1.5, 2.0):
        try:
            r = superficie_resposta(problema, tol_beta=tol, passo=passo, passo_refino=1.0, **k)
        except RuntimeError:
            continue
        r.detalhes["passo"] = passo
        return r
    raise RuntimeError("A superfície de resposta não chegou a um ponto de projeto em nenhuma abertura.")


def rsm(problema, **k) -> dict:
    """Superfície de resposta do mesmo problema, com o erro contra o FORM direto."""
    r = superficie(problema, **k)
    e = r.estudo
    d = form(problema)
    return {"beta": r.beta, "beta_direto": d.beta, "aval": r.n_avaliacoes, "rodadas": len(e.rodadas), "passo": r.passo, "convergiu": e.convergiu, "r2": e.atual.superficie.r2,
            "loo": e.atual.superficie.rmse_loo, "pf_mc": monte_carlo(e.problema(), n=400_000, rng=1).pf}


def varrer(prob, xs, alvos=ALVOS) -> dict:
    """β(x) por FORM e a menor geometria que atinge cada alvo, conferida por simulação."""
    f = lambda x: form(prob(x)).beta
    b = np.array([f(x) for x in xs])
    out = {"x": np.asarray(xs, float), "beta": b, "pf": np.array([form(prob(x)).pf for x in xs]), "alvos": {}}
    for a in alvos:
        r = menor_que_atende(f, a, xs, b, tol=.002)
        c = conferir(prob(r.adotado), n=2_000_000) if r.adotado is not None else None
        out["alvos"][a] = {"raiz": r, "conferencia": c}
    return out


def custo(v, c0, cf) -> dict:
    """Custo total esperado na varredura ``v`` para um ou mais custos de falha."""
    c0 = np.array([c0(x) for x in v["x"]])
    out = {"c0": c0, "casos": []}
    for k in cf:
        t = custo_esperado(c0, v["pf"], k)
        i = int(np.argmin(t))
        out["casos"].append({"cf": k, "total": t, "x": float(v["x"][i]), "beta": float(v["beta"][i]), "min": float(t[i])})
    return out


# ------------------------------------------------------------------ 1. sapatas
def sapatas() -> dict:
    m = MF.MODELOS["sapata"]
    lab = ensaios({"c": Variavel("lognormal", 9, .30), "phi": Variavel("lognormal", 25, .08), "gama": Variavel("normal", 17.8, .04)}, 14, 11, {("c", "phi"): -.5})
    solo = {k: Variavel("normal" if k == "gama" else "lognormal", round(lab[k]["media"], 1), round(lab[k]["cv"], 2)) for k in ("c", "phi", "gama")}
    fixo = {"gama_sat": 19.5, "zw": 5.0, "D": 1.5}
    op = {"metodo": "Vesić"}
    grupos = {"Canto": (4, 340.0, 85.0), "Borda": (6, 600.0, 150.0), "Centro": (2, 980.0, 245.0)}
    cor = {("c", "phi"): -.5}
    CVM = .30

    def fs(B, M=1.0, **v):
        return m.calcular({**fixo, **v, "B": B, "L": B, "M": M}, op)

    def variaveis(G, Q, cvm):
        v = {**{k: Variavel(x.tipo, x.media, x.cv) for k, x in solo.items()}, "G": Variavel("normal", G, .07), "Q": Variavel("gumbel", Q, .29)}
        if cvm:
            v["M"] = Variavel("lognormal", 1.0, cvm)
        return v

    def prob(B, G, Q, cvm=CVM):
        return Problema(lambda **v: fs(B, **v)["Capacidade de carga"], variaveis(G, Q, cvm), cor, 1.0, vetorizada=True)
    med = {k: v.media for k, v in solo.items()}
    res = {}
    for nome, (n, G, Q) in grupos.items():
        B0 = brentq(lambda B: float(fs(B, G=G, Q=Q, **med)["Capacidade de carga"]) - 3, .4, 6)
        B = round(math.ceil(B0 / .05 - 1e-9) * .05, 2)
        d = fs(B, G=G, Q=Q, **med)
        res[nome] = {"n": n, "G": G, "Q": Q, "B0": B0, "B": B, "det": d, "FS": float(d["Capacidade de carga"]), "form": form(prob(B, G, Q)), "form_sem_M": form(prob(B, G, Q, 0))}
    n, G, Q = grupos["Centro"]
    B = res["Centro"]["B"]
    P = prob(B, G, Q)
    comp = comparar(P)
    vs = variaveis(G, Q, CVM)
    formas = comparar_formas(vs, {"FS - 1": lambda **v: fs(B, **v)["Capacidade de carga"] - 1, "ln FS": lambda **v: np.log(fs(B, **v)["Capacidade de carga"]),
                                  "R - S (kN)": lambda **v: (fs(B, **v)["Capacidade de carga"] - 1) * (v["G"] + v["Q"])}, cor)
    parc = fatores_parciais(P, comp.form, angulos=("phi",))
    ent = {**fixo, **vs, "B": B, "L": B}
    mot = Motor(lambda **v: m.calcular(v, op), ent, {"Capacidade de carga": 3.0}, cor, {"phi": (0, 50)}, semente=SEMENTE, cv_alvo=.05, n_max=1_000_000)
    cen = mot.simular([Cenario("Nível d'água na superfície", [("zw", "fixar", 0)]), Cenario("Carga maior (G +10%, Q +50%)", [("G", "vezes", 1.1), ("Q", "vezes", 1.5)]),
                       Cenario("Escavação ao lado", [("D", "fixar", .5)]), Cenario("Com provas de carga em placa", [("M", "cv", .15)])])
    v = varrer(lambda b: prob(b, G, Q), np.round(np.arange(1.3, 3.01, .05), 2))
    hs = lambda b: max(.4, .25 * b)
    c0 = lambda b: 1600 * b * b * hs(b) + 90 * (b + .6) ** 2 * 1.5
    cus = custo(v, c0, (200e3, 1e6, 5e6))
    # edifício: 12 sapatas em série
    N = 2_000_000
    r = np.random.default_rng(SEMENTE)
    base = Problema(lambda **k: 0.0, {k: vs[k] for k in ("c", "phi", "gama", "M")}, cor)

    def edificio(comum):
        falha, por = np.zeros(N, bool), 0
        X = base.nataf.u_para_x(r.standard_normal((N, 4)))
        for g in res.values():
            for _ in range(g["n"]):
                if not comum:  # solo próprio de cada sapata; o erro do método continua comum
                    X[:, :3] = base.nataf.u_para_x(r.standard_normal((N, 4)))[:, :3]
                Gx = Variavel("normal", g["G"], .07).amostrar(N, r)
                Qx = Variavel("gumbel", g["Q"], .29).amostrar(N, r)
                falha |= fs(g["B"], c=X[:, 0], phi=X[:, 1], gama=X[:, 2], M=X[:, 3], G=Gx, Q=Qx)["Capacidade de carga"] < 1
        return float(falha.mean())
    pfs = [g["form"].pf for g in res.values() for _ in range(g["n"])]
    sis = {"limites": serie(pfs=pfs), "comum": edificio(True), "proprio": edificio(False), "pfs": pfs}
    metodos = {k: float(m.calcular({**fixo, **med, "B": B, "L": B, "M": 1, "G": G, "Q": Q}, {"metodo": k})["Capacidade de carga"]) for k in ("Vesić", "Terzaghi", "Meyerhof")}
    return {"lab": lab, "solo": solo, "fixo": fixo, "grupos": res, "comp": comp, "formas": formas, "parciais": parc, "cenarios": cen, "varredura": v, "custo": cus, "c0": c0,
            "sistema": sis, "rsm": rsm(P), "metodos": metodos, "problema": P, "cvm": CVM, "B": B, "G": G, "Q": Q}


# ------------------------------------------------------------------ 2. estacas
def terreno_estacas():
    """Sondagens, locação, cargas e diário de cravação simulados."""
    r = np.random.default_rng(77)
    furos = []
    for nome, (x, y, cota, g) in {"SP-01": (3, 3, 100.1, 1.10), "SP-02": (25, 2, 99.9, 1.00), "SP-03": (14, 9, 100.0, 1.04), "SP-04": (2, 16, 99.8, .88), "SP-05": (26, 16, 100.0, .97)}.items():
        z = np.arange(1, 23)
        medio = np.where(z <= 6, 3 + .7 * z, np.where(z <= 13, 5 + 1.15 * (z - 3), 17 + 1.9 * (z - 13)))
        N = np.maximum(2, np.round(medio * g * r.normal(1, .12, len(z))))
        solo = ["argila arenosa" if k <= 6 else "silte arenoso" if k <= 13 else "areia siltosa" for k in z]
        furos.append(Sondagem(nome, x, y, cota, z, N, solo))
    est, car = [], []
    k = 0
    for y in (2, 9, 16):
        for x in (3, 10.5, 18, 25.5):
            k += 1
            borda = (y != 9) + (x in (3, 25.5))
            n = {0: 4, 1: 3, 2: 2}[borda]
            tot = n * r.normal(560, 30)
            car.append((f"P{k}", round(.8 * tot, -1), round(.2 * tot, -1)))
            for a, (dx, dy) in enumerate(BS.arranjo(n, 1.2)):
                est.append((f"E{k}{'ABCD'[a]}", f"P{k}", round(x + dx, 2), round(y + dy, 2)))
    return furos, pd.DataFrame(est, columns=["estaca", "pilar", "x", "y"]), pd.DataFrame(car, columns=["pilar", "carga_permanente", "carga_variavel"])


def estacas() -> dict:
    furos, est, car = terreno_estacas()
    pre = Estaca("pré-moldada", .40)
    vm, vcv, fonte = EQ.vies_sugerido("pré-moldada", "Aoki-Velloso")
    op = EQ.Opcoes(estaca=pre, metodo="Aoki-Velloso", cota_arrasamento=99.0, vies_media=vm, vies_cv=vcv)
    Ls = np.arange(8, 19.01, .5)
    tab = EQ.varrer_comprimentos(furos, est, car, op, Ls)
    atende = {}
    for L in Ls:
        try:
            n = EQ.verificar_nbr6122(EQ.analisar_projeto(furos, est, car, replace(op, comprimento=float(L))))
        except SondagemCurta:
            continue
        atende[float(L)] = n["sem_prova"]["atende"] and n["caracteristica"]["atende"]
    L = next(k for k, v in atende.items() if v)
    op = replace(op, comprimento=L)
    res = EQ.analisar_projeto(furos, est, car, op)
    nor = EQ.verificar_nbr6122(res)
    aj = EQ.ajuste_resistencia(res)
    mc = EQ.monte_carlo_estaqueamento(res, n=2_000_000)
    # métodos semiempíricos na mesma obra
    met = {}
    for k in METODOS:
        m_, c_, _ = EQ.vies_sugerido("pré-moldada", k)
        x = EQ.analisar_projeto(furos, est, car, replace(op, metodo=k, vies_media=m_, vies_cv=c_))
        met[k] = {"R": x.mu_R / m_, "FS": x.fs_previsto, "v_solo": x.v_solo, "vies": (m_, c_), "beta": x.beta(), "pf": x.pf()}
    # um pilar médio: comparação de métodos e projeto inverso
    ac = PI.Acoes(float(res.estacas.G.mean()), float(res.estacas.Q.mean()))
    ava = lambda l: PI.avaliar_estaca(furos, op, ac, "comprimento", float(l))
    a = ava(L)
    P = a["problema"]
    comp = comparar(P)
    formas = comparar_formas(P.variaveis, {"FS - 1": lambda **v: a["R"] * v["solo"] * v["resistencia"] / (v["permanente"] + v["variavel"]) - 1,
                                           "ln FS": lambda **v: np.log(a["R"] * v["solo"] * v["resistencia"] / (v["permanente"] + v["variavel"])), "R - S (kN)": lambda **v: a["R"] * v["solo"] * v["resistencia"] - v["permanente"] - v["variavel"]})
    var = varrer(lambda l: ava(l)["problema"], [x for x in np.arange(8, 19.01, .5) if ava(x)])
    c0 = lambda l: 2500 + 230 * l
    cus = custo(var, c0, (50e3, 250e3, 1e6))
    # cenários com o modelo de duas camadas, no perfil médio
    N = np.mean([f.nspt for f in furos], axis=0)
    z = furos[0].prof
    ponta = L + 1.0  # arrasamento 1 m abaixo da boca média
    m = MF.MODELOS["estaca"]
    ent = {"N1": Variavel("lognormal", float(N[(z >= 1) & (z <= 6)].mean()), .20), "L1": 5.5, "N2": Variavel("lognormal", float(N[(z > 6) & (z <= ponta)].mean()), .20), "L2": ponta - 6.5,
           "Np": Variavel("lognormal", float(np.interp(ponta, z, N)), .25), "M": Variavel("lognormal", vm, vcv), "d": .40, "G": Variavel("normal", ac.G, .07), "Q": Variavel("gumbel", ac.Q, .29)}
    solo_p = furos[0].solo[int(np.argmin(np.abs(z - ponta)))]
    opc = {"tipo": "pré-moldada", "solo1": "argila arenosa", "solo2": "silte arenoso", "solo_p": solo_p, "limitar": "não"}
    mot = Motor(lambda **v: m.calcular(v, opc), ent, {"Capacidade de carga": 2.0}, {("N2", "Np"): .5}, semente=SEMENTE, cv_alvo=.05, n_max=1_000_000)
    cen = mot.simular([Cenario("Carga maior (G +10%, Q +50%)", [("G", "vezes", 1.1), ("Q", "vezes", 1.5)]), Cenario("Solo 25% mais fraco", [(k, "vezes", .75) for k in ("N1", "N2", "Np")]),
                       Cenario("Escavação de 3 m após a cravação", [("L1", "fixar", 2.5)]), Cenario("Com provas de carga", [("M", "cv", .08)])])
    # bloco como sistema
    inc = BS.Incertezas(cv_carga=float(res.estacas.v_S.mean()), cv_metodo=vcv, cv_solo=res.v_solo)
    blocos = []
    for n in (1, 2, 3, 4):
        xy = BS.arranjo(n, 1.2)
        k = dict(N=n * ac.S, R=a["R"], xy=xy, inc=inc, n=200_000)
        blocos.append({"n": n, "indep_ductil": BS.pf_bloco(rho=0.0, psi=1.0, **k).pf, "indep_fragil": BS.pf_bloco(rho=0.0, psi=0.0, **k).pf,
                       "ductil": BS.pf_bloco(theta_h=50.0, psi=1.0, **k).pf, "fragil": BS.pf_bloco(theta_h=50.0, psi=0.0, **k).pf, "estaca": BS.pf_bloco(theta_h=50.0, psi=0.0, **k).pf_estaca})
    # obra executada: resistência verdadeira sorteada e nega medida
    r = np.random.default_rng(5)
    e = res.estacas
    ver = e.R_previsto.to_numpy() * Variavel("lognormal", 1.0, .17).amostrar(len(e), r)
    Wr, Wp, h = 40.0, round(25 * pre.Ap * L, 1), .8
    nega = np.round(Wr ** 2 * Wp * h / (Wr + Wp) ** 2 * .4 / ver * 1e4 * r.normal(1, .10, len(e)), 1)
    crav = pd.DataFrame({"estaca": e.estaca, "peso_martelo": Wr, "peso_estaca": Wp, "altura_queda": h, "nega_10_golpes": nega})
    exe = EQ.analisar_cravacao(est, car, crav, replace(op, vies_media=1.0, vies_cv=vcv))
    fraca = exe.estacas.loc[exe.estacas.FS.idxmin()]
    return {"furos": furos, "estacas": est, "cargas": car, "op": op, "fonte_vies": fonte, "tab": tab, "atende": atende, "L": L, "res": res, "norma": nor, "ajuste": aj, "mc": mc, "metodos": met, "ac": ac, "aval": a,
            "comp": comp, "formas": formas, "varredura": var, "custo": cus, "c0": c0, "cenarios": cen, "blocos": blocos, "inc": inc, "cravacao": exe, "nega": crav, "fraca": fraca, "Wp": Wp,
            "decomp": decompor_fs(res.fs_previsto, res.v_solo, res.v_S), "decomp_total": decompor_fs(res.fs, res.v_R, res.v_S), "fs_alvos": {b: fs_para_beta(b, res.v_R, res.v_S) for b in ALVOS},
            "rsm": rsm(P), "parciais": fatores_parciais(P, comp.form), "serie": serie(pfs=[b for n in e.groupby("pilar").size() for b in [next(x["fragil"] for x in blocos if x["n"] == n)]]), "ent": ent}


# ------------------------------------------------------------------ 3. muro de arrimo
def muro() -> dict:
    m = MF.MODELOS["muro"]
    lab = ensaios({"phi1": Variavel("lognormal", 32, .07), "c2": Variavel("lognormal", 14, .30), "phi2": Variavel("lognormal", 29, .09)}, 12, 21, {("c2", "phi2"): -.5})
    geo = {"H": 5.0, "bp": .9, "bt": .30, "bb": .50, "hb": .50, "D": 1.0, "gama_c": 25.0, "gama1_sat": 20.0, "gama2": 18.0, "kd": 2 / 3, "kc": .5, "hw": 0.0}
    vs = {k: Variavel("lognormal", round(lab[k]["media"], 1), round(lab[k]["cv"], 2)) for k in ("phi1", "c2", "phi2")}
    vs |= {"gama1": Variavel("normal", 18.0, .05), "q": Variavel("gumbel", 10.0, .29)}
    cor = {("c2", "phi2"): -.5}
    modos = [s[0] for s in m.saidas]
    mins = {s[0]: s[1] for s in m.saidas}
    calc = lambda B, **v: m.calcular({**geo, **v, "B": B}, {})
    med = {k: v.media for k, v in vs.items()}
    cand = np.round(np.arange(2.0, 7.01, .1), 2)
    folga = lambda B: min(float(calc(B, **med)[s]) / mins[s] for s in modos)
    B = float(next(b for b in cand if folga(b) >= 1))
    d = calc(B, **med)

    def prob(b, s, **troca):
        if s == CONJUNTO:
            f = lambda **v: np.minimum.reduce([calc(b, **troca, **v)[k] for k in modos])
        else:
            f = lambda **v: calc(b, **troca, **v)[s]
        return Problema(f, {k: Variavel(x.tipo, x.media, x.cv) for k, x in vs.items()}, cor, 1.0, vetorizada=True)
    ps = {s: prob(B, s) for s in modos}
    fs_ = {s: form(ps[s]) for s in modos}
    R = correlacao_modos(list(fs_.values()))
    sis = serie(betas=[f.beta for f in fs_.values()], correlacao=R)
    mot = Motor(lambda **v: m.calcular(v, {}), {**geo, **vs, "B": B}, mins, cor, {"phi1": (5, 50), "phi2": (0, 50)}, semente=SEMENTE, cv_alvo=.05, n_max=1_000_000)
    cen = mot.simular([Cenario("Drenagem obstruída (água a 2 m)", [("hw", "fixar", 2.0)]), Cenario("Drenagem obstruída (água a 3,5 m)", [("hw", "fixar", 3.5)]), Cenario("Sobrecarga em dobro", [("q", "vezes", 2)]),
                       Cenario("Aterro mal compactado", [("phi1", "vezes", .85)]), Cenario("Escavação na frente", [("D", "fixar", 0.0)])])
    crit = min(modos, key=lambda s: fs_[s].beta)
    comp = comparar(prob(B, CONJUNTO), modos=list(ps.values()))
    compm = {s: comparar(ps[s]) for s in modos}
    formas = comparar_formas(vs, {"FS - 1": lambda **v: calc(B, **v)[crit] - 1, "ln FS": lambda **v: np.log(calc(B, **v)[crit]),
                                  "R - S (kN/m)": lambda **v: (calc(B, **v)[crit] - 1) * calc(B, **v)[{modos[0]: "Mt", modos[1]: "Eh", modos[2]: "V"}[crit]]}, cor)

    def pf_sis(b):
        f = [form(prob(b, s)) for s in modos]
        return serie(betas=[x.beta for x in f], correlacao=correlacao_modos(f))["primeira_ordem"], f
    xs = np.round(np.arange(max(B - 1.2, 2.2), B + 1.81, .1), 2)
    lin = [pf_sis(b) for b in xs]
    v = {"x": xs, "pf": np.array([p for p, _ in lin]), "modos": {s: np.array([f[i].beta for _, f in lin]) for i, s in enumerate(modos)}}
    v["beta"] = np.array([beta_de_pf(p) for p in v["pf"]])
    v["alvos"] = {a: {"raiz": menor_que_atende(lambda b: beta_de_pf(pf_sis(b)[0]), a, xs, v["beta"], tol=.002)} for a in ALVOS}
    for a in ALVOS:
        x = v["alvos"][a]["raiz"].adotado
        v["alvos"][a]["conferencia"] = monte_carlo(prob(x, CONJUNTO), n=3_000_000, rng=1) if x else None
    c0 = lambda b: 1900 * (b * geo["hb"] + (geo["bt"] + geo["bb"]) / 2 * (geo["H"] - geo["hb"])) + 60 * b * geo["H"]
    return {"lab": lab, "vs": vs, "geo": geo, "B": B, "det": d, "mins": mins, "modos": modos, "form": fs_, "R": R, "sistema": sis, "cenarios": cen, "critico": crit, "comp": comp, "compm": compm, "formas": formas,
            "parciais": fatores_parciais(ps[crit], fs_[crit], angulos=("phi1", "phi2")), "varredura": v, "custo": custo(v, c0, (50e3, 200e3, 1e6)), "c0": c0, "rsm": {s: rsm(ps[s]) for s in modos}, "cor": cor}


# ------------------------------------------------------------------ 4. cortina de estacas
def cortina() -> dict:
    lab = ensaios({"c1": Variavel("lognormal", 8, .30), "phi1": Variavel("lognormal", 26, .08), "phi2": Variavel("lognormal", 34, .07)}, 12, 31, {("c1", "phi1"): -.4})
    geo = {"t1": 3.0, "gama1_sat": 19.5, "gama2_sat": 20.5, "gama2": 19.0}
    H, s, d_est = 4.0, .60, .50
    vs = {k: Variavel("lognormal", round(lab[k]["media"], 1), round(lab[k]["cv"], 2)) for k in ("c1", "phi1", "phi2")}
    vs |= {"gama1": Variavel("normal", 17.5, .05), "q": Variavel("gumbel", 10.0, .29)}
    med = {k: v.media for k, v in vs.items()}
    Z1, Z15 = CT.ficha_teorica(H=H, **geo, **med), CT.ficha_teorica(1.5, H=H, **geo, **med)
    D = math.ceil(1.2 * Z15 / .25 - 1e-9) * .25
    d = CT.fs_cortina(H=H, D=D, s=s, **geo, **med)
    Mk = float(d["Mmax"]) * s
    fck, arm = 25.0, None
    for n, b in ((6, 12.5), (8, 12.5), (6, 16), (8, 16), (10, 16), (8, 20), (10, 20), (12, 20)):
        if CT.momento_resistente(d_est, n, b, .07, fck / 1.4, 500 / 1.15) >= 1.4 * Mk:
            arm = (n, b)
            break
    MRd = CT.momento_resistente(d_est, *arm, .07, fck / 1.4, 500 / 1.15)
    MRm = CT.momento_resistente(d_est, *arm, .07, fck + 1.65 * 4, 1.08 * 500)     # resistências médias
    vs |= {"MR": Variavel("lognormal", round(MRm, 0), .08), "Mp": Variavel("lognormal", 1.0, .15)}
    cor = {("c1", "phi1"): -.4}
    modos = list(CT.MODOS)
    mins = {modos[0]: 1.5, modos[1]: 1.4}

    def f(D, e=0.0, hw=0.0, **v):  # e: escavação abaixo da cota de projeto
        return CT.fs_cortina(H=H + e, D=D - e, s=s, hw=hw, **geo, **v)

    def prob(D_, k, **t):
        g = (lambda **v: np.minimum(*(f(D_, **t, **v)[m] for m in modos))) if k == CONJUNTO else (lambda **v: f(D_, **t, **v)[k])
        return Problema(g, {a: Variavel(x.tipo, x.media, x.cv) for a, x in vs.items()}, cor, 1.0, vetorizada=True)
    ps = {k: prob(D, k) for k in modos}
    fs_ = {k: form(ps[k]) for k in modos}
    R = correlacao_modos(list(fs_.values()))
    sem = {k: v for k, v in vs.items() if k != "Mp"}
    sem_vies = form(Problema(lambda **v: f(D, **v)[modos[0]], sem, cor, 1.0, vetorizada=True))
    sis = serie(betas=[x.beta for x in fs_.values()], correlacao=R)
    mot = Motor(f, {**vs, "D": D, "e": 0.0, "hw": 0.0}, mins, cor, {"phi1": (5, 50), "phi2": (5, 50)}, semente=SEMENTE, cv_alvo=.05, n_max=1_000_000)
    cen = mot.simular([Cenario("Água 1 m acima da escavação", [("hw", "fixar", 1.0)]), Cenario("Água 2 m acima da escavação", [("hw", "fixar", 2.0)]), Cenario("Escavação 0,40 m abaixo do projeto", [("e", "fixar", .4)]),
                       Cenario("Sobrecarga em dobro", [("q", "vezes", 2)])])
    comp = {k: comparar(ps[k]) for k in modos}
    conj = comparar(prob(D, CONJUNTO), modos=list(ps.values()))
    formas = comparar_formas(vs, {"FS - 1": lambda **v: f(D, **v)[modos[0]] - 1, "ln FS": lambda **v: np.log(f(D, **v)[modos[0]]), "Mp - Ma (kN·m/m)": lambda **v: f(D, **v)["passivo"] - f(D, **v)["ativo"]}, cor)
    v = varrer(lambda x: prob(x, modos[0]), np.round(np.arange(4.0, 12.01, .25), 2))
    vw = varrer(lambda x: prob(x, modos[0], hw=1.0), np.round(np.arange(4.0, 14.01, .25), 2))
    c0 = lambda x: (H + x) / s * 260
    return {"lab": lab, "vs": vs, "geo": geo, "H": H, "s": s, "d": d_est, "Z1": Z1, "Z15": Z15, "D": D, "det": f(D, **{k: x.media for k, x in vs.items()}), "Mk": Mk, "arm": arm, "MRd": MRd, "MRm": MRm, "fck": fck,
            "mins": mins, "modos": modos, "form": fs_, "sem_vies": sem_vies, "R": R, "sistema": sis, "cenarios": cen, "comp": comp, "conj": conj, "formas": formas, "parciais": fatores_parciais(ps[modos[0]], fs_[modos[0]], angulos=("phi1", "phi2")),
            "varredura": v, "varredura_agua": vw, "custo": custo(v, c0, (20e3, 100e3, 500e3)), "c0": c0, "rsm": {k: rsm(ps[k], max_rodadas=8) for k in modos}, "cor": cor}


# ------------------------------------------------------------------ 5. talude
H_T, I_T = 10.0, 40.0
VT = {"c": ("lognormal", 8, .40), "phi": ("lognormal", 30, .10), "gama": ("normal", 18, .05)}
COR_T = {("c", "phi"): -.3}


@functools.lru_cache(maxsize=None)
def _malha(i):
    return TaludeBishop(H_T, i, centros=(40, 40), raios=50)


def fs_bishop(H, i, c, phi, gama, gama_sat, hw):
    """Bishop próprio com malha de busca mais fina que a padrão, na altura do talude da obra."""
    return _malha(float(i)).fs(c, phi, gama, gama_sat, hw)


def var_talude(hw=6.0):
    v = {k: Variavel(*x) for k, x in VT.items()}
    v["hw"] = Variavel("beta", hw, desvio=1.5, minimo=0, maximo=H_T)
    return v


def _rsm_talude(i, v=None, tol=.05):
    p = Problema(lambda c, phi, gama, hw: fs_bishop(H_T, i, c, phi, gama, gama + 2, min(max(hw, 0), H_T)), v or var_talude(), COR_T, 1.0, vetorizada=False)
    return superficie(p, tol)


def ler(nome):
    return json.loads((DADOS / f"fase10_{nome}_resultados.json").read_text(encoding="utf-8"))


def programas() -> dict:
    """Refaz as rodadas do Slide e do PLAXIS da Fase 10 com os fatores de segurança (FS) guardados."""
    casos = lambda X: [caso_homogeneo(H_T, I_T, *x) for x in X]
    out = {}
    for nome, arqs, sw, va in (("Slide (Spencer)", ("r1", "s2", "s3"), "slide2", "circular"), ("PLAXIS (ψ = 0)", ("r1", "p2"), "plaxis2d", "psi0"), ("PLAXIS (ψ = φ')", ("f1", "f2"), "plaxis2d", "psiphi")):
        e = EstudoRSM(var_talude(), COR_T, limite=1, tol_beta=.05)
        for a in arqs:
            e.registrar(fs_dos_casos(ler(a), casos(e.pontos()), sw, va, "spencer"))
        mc = monte_carlo(e.problema(), n=400_000, rng=1)
        m1 = monte_carlo(e.problema(e.rodadas[0].superficie), n=200_000, rng=1)
        out[nome] = {"estudo": e, "beta": e.atual.form.beta, "pf": mc.pf, "n": 25 * len(arqs), "fs_mediana": float(e.rodadas[0].y[0]), "media": m1.media_g, "desvio": m1.desvio_g, "imp": e.atual.form.importancia, "x": e.atual.form.x_estrela,
                     "loo": e.atual.superficie.rmse_loo}
    # amostragem por importância com 300 análises diretas do Slide
    e = out["Slide (Spencer)"]["estudo"]
    u = np.asarray(e.rodadas[0].form.u_estrela)
    U = np.random.default_rng(2027).standard_normal((300, 4)) + u
    fs = fs_dos_casos(ler("is"), casos(e.nataf.u_para_x(U)), "slide2", "circular", "spencer")
    ok = np.isfinite(fs)
    w = np.exp(-U[ok] @ u + u @ u / 2)
    y = (fs[ok] < 1) * w
    p, dp = float(y.mean()), float(y.std(ddof=1) / math.sqrt(ok.sum()))
    s = e.atual.superficie(e.nataf.u_para_x(U))[ok]
    out["validacao"] = {"n": int(ok.sum()), "pf": p, "ic": (p - 1.96 * dp, p + 1.96 * dp), "rmse": float(np.sqrt(np.mean((s - fs[ok]) ** 2))), "fs": fs[ok], "sup": s}
    return out


def talude() -> dict:
    prog = programas()
    med = dict(c=8, phi=30, gama=18, hw=6)
    det = fs_bishop(H_T, I_T, 8, 30, 18, 20, 6)
    base = _rsm_talude(I_T)
    e = prog["Slide (Spencer)"]["estudo"]
    ps = e.problema()
    comp = comparar(ps)
    formas = comparar_formas(e.variaveis, {"FS - 1": lambda **v: e.atual.superficie.funcao()(**v) - 1, "ln FS": lambda **v: np.log(np.maximum(e.atual.superficie.funcao()(**v), .05))}, COR_T)
    parc = fatores_parciais(ps, comp.form, angulos=("phi",))
    mot = Motor(lambda **v: {"Ruptura circular": e.rodadas[0].superficie.funcao()(**v)}, e.variaveis, {"Ruptura circular": 1.5}, COR_T, semente=SEMENTE, cv_alvo=.05)
    sens = mot.simular([])[0].saidas["Ruptura circular"]
    cen = {"Projeto original": base}
    for nome, tr in {"Chuva prolongada (água a 8,5 m)": {"hw": Variavel("beta", 8.5, desvio=1.0, minimo=0, maximo=10)}, "Drenos profundos (água a 3 m)": {"hw": Variavel("beta", 3.0, desvio=1.0, minimo=0, maximo=10)},
                     "Mais ensaios (CV de c' de 0,40 para 0,20)": {"c": Variavel("lognormal", 8, .20)}, "Coesão 30% menor": {"c": Variavel("lognormal", 5.6, .40)}}.items():
        cen[nome] = _rsm_talude(I_T, {**var_talude(), **tr})
    det_cen = {"Projeto original": det, "Chuva prolongada (água a 8,5 m)": fs_bishop(H_T, I_T, 8, 30, 18, 20, 8.5), "Drenos profundos (água a 3 m)": fs_bishop(H_T, I_T, 8, 30, 18, 20, 3),
               "Mais ensaios (CV de c' de 0,40 para 0,20)": det, "Coesão 30% menor": fs_bishop(H_T, I_T, 5.6, 30, 18, 20, 6)}
    # projeto inverso: inclinação, em ordem de abatimento
    faixas = {"Sem drenos": np.arange(40, 21.9, -1.0), "Com drenos": np.arange(40, 25.9, -1.0)}
    drenado = {**var_talude(), "hw": Variavel("beta", 3.0, desvio=1.0, minimo=0, maximo=10)}
    v = {}
    for nome, vs in (("Sem drenos", None), ("Com drenos", drenado)):
        inc = faixas[nome]
        r = [_rsm_talude(i, vs) for i in inc]
        b = np.array([x.beta for x in r])
        hw = 6 if vs is None else 3
        F = np.array([fs_bishop(H_T, i, 8, 30, 18, 20, hw) for i in inc])
        v[nome] = {"x": inc, "beta": b, "pf": np.array([x.pf for x in r]), "FS": F, "aval": sum(x.n_avaliacoes for x in r), "alvos": {a: next((float(i) for i, y in zip(inc, b) if y >= a), None) for a in ALVOS}, "forms": [x.estudo.atual.form for x in r],
                   "norma": next((float(i) for i, y in zip(inc, F) if y >= 1.5), None)}
    area = lambda i: H_T ** 2 / 2 * (1 / math.tan(math.radians(i)) - 1 / math.tan(math.radians(I_T)))
    c0 = lambda i, dr: 35 * area(i) + 25 * H_T / math.sin(math.radians(i)) + (900 if dr else 0)
    cus = {}
    for nome, dr in (("Sem drenos", False), ("Com drenos", True)):
        cus[nome] = custo(v[nome], lambda i: c0(i, dr), (20e3, 100e3, 500e3))
    # ruptura rasa em série com a circular, no talude original
    raso = lambda c, phi, gama, hw: fs_talude_infinito(c, phi, gama, gama + 2, 1.5, I_T, .5)["FS"]
    rasos = [form(Problema(lambda i=i, **k: fs_talude_infinito(k["c"], k["phi"], k["gama"], k["gama"] + 2, 1.5, i, .5)["FS"], var_talude(), COR_T, 1.0, vetorizada=True)) for i in v["Sem drenos"]["x"]]
    beta_raso = np.array([x.beta for x in rasos])
    pf_junto = np.array([serie(betas=[a.beta, b.beta], correlacao=correlacao_modos([a, b]))["primeira_ordem"] for a, b in zip(v["Sem drenos"]["forms"], rasos)])
    fr = form(Problema(raso, var_talude(), COR_T, 1.0, vetorizada=True))
    fc = e.atual.form
    R = correlacao_modos([fc, fr])
    sis = serie(betas=[fc.beta, fr.beta], correlacao=R)
    sup = e.atual.superficie.funcao()
    mcs = monte_carlo(Problema(lambda **k: np.minimum(sup(**k), raso(**k)), var_talude(), COR_T, 1.0, vetorizada=True), n=1_000_000, rng=1)
    return {"prog": prog, "det": det, "base": base, "comp": comp, "formas": formas, "parciais": parc, "sens": sens, "cenarios": cen, "det_cen": det_cen, "varredura": v, "custo": cus, "c0": c0, "area": area, "raso": fr, "beta_raso": beta_raso, "beta_junto": np.array([beta_de_pf(p) for p in pf_junto]), "raso_det": float(raso(**med)), "R": R, "sistema": sis, "mc_sis": mcs}
