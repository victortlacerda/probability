"""Projeto inverso do app de Aoki: comprimento ou diâmetro que atinge o β alvo e menor custo total esperado (Fase 7)."""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
from scipy import optimize, stats

from geotecnia import projeto_inverso as pi
from geotecnia.estaqueamento import BETA_ALVO, FS_COM_PROVA, FS_SEM_PROVA
from nucleo import conferir, custo_esperado, menor_que_atende

from . import figuras as fig
from .analise import Contexto, _num
from ..comum.formato import fpf, num

BETA_PROPRIO = "Índice de confiabilidade (β) próprio"
PF_PROPRIA = "Probabilidade de falha (pf) própria"
TODO = "Terreno todo"
VARIAVEIS = {"comprimento": ("comprimento", "Comprimento", "m", 1), "diametro": ("diâmetro", "Diâmetro", "m", 2)}
CUSTOS = {"custo_metro": "Custo da estaca por metro", "custo_bloco": "Custo do bloco por estaca", "custo_mobilizacao": "Mobilização",
          "falha_reforco": "Reforço", "falha_atraso": "Atraso", "falha_dano": "Dano"}
PADRAO = {"variavel": "comprimento", "alvo": "Whitman (1984), pf de 1%", "alvo_beta": 3, "alvo_n": 1000, "carga": "maior", "com_prova": False,
          "distribuicao": "lognormal", "de": "", "ate": "", "passo": "",
          "custo_metro": 200, "custo_bloco": 900, "custo_mobilizacao": 30000, "falha_reforco": 20000, "falha_atraso": 10000, "falha_dano": 10000,
          "custos_exemplo": True}


def esquema() -> dict:
    return {"alvos": [*BETA_ALVO, BETA_PROPRIO, PF_PROPRIA], "padrao": PADRAO}


@dataclass
class Trecho:
    """Resultado para um conjunto de sondagens: o terreno todo ou um furo."""
    nome: str
    acoes: pi.Acoes
    pontos: list              # um dict por geometria candidata
    alvo: object              # Raiz
    norma: object
    caracteristica: object

    def em(self, x):
        return next((p for p in self.pontos if x is not None and abs(p["x"] - x) < 1e-9), None)

    @property
    def diferenca(self):
        """Adotado pela confiabilidade menos o do fator de segurança (FS) global."""
        a, b = self.alvo.adotado, self.norma.adotado
        return None if a is None or b is None else a - b


@dataclass
class Inverso:
    c: Contexto
    p: dict
    beta_alvo: float
    alvo_nome: str
    fs_norma: float
    trechos: list
    simulacao: object
    custos: dict
    cv_limite: float | None
    curva_cv: tuple
    avisos: list
    conclusao: list

    @property
    def todo(self) -> Trecho:
        return self.trechos[0]

    @property
    def rotulo(self):
        return VARIAVEIS[self.p["variavel"]]

    def figuras(self, formato="png"):
        nome, Nome, un, casas = self.rotulo
        eixo = f"{Nome} da estaca ({un})"
        itens = [("inv_beta", f"Índice de confiabilidade (β) em função do {nome} da estaca", fig.inverso_beta, self, eixo),
                 ("inv_custo", f"Custo total esperado por estaca em função do {nome}", fig.inverso_custo, self, eixo)]
        if len(self.curva_cv[0]) > 1:
            itens.append(("inv_cv", f"{Nome} necessário em função do coeficiente de variação (CV) da resistência", fig.inverso_cv, self, eixo))
        return [(k, leg, fig.salvar(f, *a, formato=formato)) for k, leg, f, *a in itens]


def _candidatos(p, c):
    comp = p["variavel"] == "comprimento"
    fim = min(f.prof[-1] - (f.cota - c.res.opcoes.cota_arrasamento) for f in c.furos) - 1
    padrao = (3.0, fim, .5) if comp else (.25, 1.20, .05)
    vazio = lambda k: str(p[k] if p[k] is not None else "").strip() == ""
    a, b, d = (v if vazio(k) else _num(p, k, n) for k, v, n in zip(("de", "ate", "passo"), padrao, ("De", "Até", "Passo")))
    if not (0 < a < b and d > 0):
        raise ValueError("Faixa de busca: use valores positivos, com o primeiro menor que o último.")
    if (b - a) / d > 200:
        raise ValueError("Faixa de busca com mais de 200 candidatos: aumente o passo.")
    return np.round(np.arange(a, b + d * 1e-6, d), 4)


def _trecho(nome, furos, d, c, p, xs, fs_norma, alvo):
    op = c.res.opcoes
    e = d.loc[d.S.idxmax()] if p["carga"] == "maior" else d[["G", "Q"]].mean()
    ac = pi.Acoes(float(e.G), float(e.Q), op.cv_qd, op.cv_ql)
    f = lambda x: pi.avaliar_estaca(furos, op, ac, p["variavel"], x, p["distribuicao"])
    pontos = [r for r in map(f, xs) if r]
    if not pontos:
        return Trecho(nome, ac, [], *[menor_que_atende(None, 1, [], [])] * 3)
    x = [q["x"] for q in pontos]
    raiz = lambda chave, meta: menor_que_atende(lambda v: f(v)[chave], meta, x, [q[chave] for q in pontos], tol=.01 if p["variavel"] == "comprimento" else .002)
    return Trecho(nome, ac, pontos, raiz("beta", alvo), raiz("FS", fs_norma), raiz("FS_k", 1.0))


def _menor(raiz, un, casas, ate):
    return f"não atinge até {num(ate, casas)} {un}" if raiz.adotado is None else f"{num(raiz.adotado, casas)} {un}"


def analisar(c: Contexto, entrada: dict) -> Inverso:
    """Projeto inverso a partir da análise já feita. Precisa das sondagens."""
    if c.cravacao:
        raise ValueError("O projeto inverso usa as sondagens. Em \"De onde vem a resistência\", escolha Sondagens (projeto).")
    p = {**PADRAO, **{k: v for k, v in (entrada or {}).items() if k in PADRAO}}
    if p["variavel"] not in VARIAVEIS or p["distribuicao"] not in pi.DISTS:
        raise ValueError("Escolha de variável ou de distribuição desconhecida.")
    est = c.res.opcoes.estaca
    if p["variavel"] == "diametro" and (est.area_ponta or est.perimetro):
        raise ValueError("Com área da ponta ou perímetro próprios, o diâmetro não define a estaca. Zere os dois ou busque pelo comprimento.")
    if p["alvo"] in BETA_ALVO:
        alvo, nome = BETA_ALVO[p["alvo"]][0], p["alvo"]
    elif p["alvo"] == BETA_PROPRIO:
        alvo, nome = _num(p, "alvo_beta", "Índice de confiabilidade (β) alvo"), "valor informado"
    else:
        k = _num(p, "alvo_n", "Uma falha a cada quantas estacas")
        if not 2 < k <= 1e12:
            raise ValueError("Uma falha a cada quantas estacas: use um número maior que 2.")
        alvo, nome = float(stats.norm.isf(1 / k)), f"uma falha a cada {num(k, 0)} estacas"
    if not 0 < alvo < 8:
        raise ValueError("O índice de confiabilidade (β) alvo deve ficar entre 0 e 8.")
    custo = {k: _num(p, k, n) for k, n in CUSTOS.items()}
    if min(custo.values()) < 0:
        raise ValueError("Os custos não podem ser negativos.")
    p.update(custo)
    fs = FS_COM_PROVA if p["com_prova"] else FS_SEM_PROVA
    xs, d, op = _candidatos(p, c), c.res.estacas, c.res.opcoes
    if p["variavel"] == "diametro" and "comprimento" in c.tabelas["estacas"]:
        op = replace(op, comprimento=float(d.comprimento.median()))
        c = replace(c, res=replace(c.res, opcoes=op))
    trechos = [_trecho(TODO, c.furos, d, c, p, xs, fs, alvo)]
    if not trechos[0].pontos:
        raise ValueError("Nenhuma geometria da faixa pode ser calculada: todas passam do fim de alguma sondagem.")
    if len(c.furos) > 1:
        for f in c.furos:
            q = d[d.furo == f.nome]
            if len(q):
                trechos.append(_trecho(f.nome, [f], q, c, p, xs, fs, alvo))
    t = trechos[0]
    nome_v, _, un, casas = VARIAVEIS[p["variavel"]]
    ate = t.pontos[-1]["x"]
    final = t.em(t.alvo.adotado)
    sim = conferir(final["problema"]) if final else None

    # custo por estaca
    x = np.array([q["x"] for q in t.pontos])
    pf = np.array([q["pf"] for q in t.pontos])
    n = len(d)
    L = x if p["variavel"] == "comprimento" else np.full(len(x), op.comprimento)
    metro = custo["custo_metro"] * (np.ones(len(x)) if p["variavel"] == "comprimento" else (x / est.dimensao) ** 2)
    inicial = metro * L + custo["custo_bloco"] + custo["custo_mobilizacao"] / n
    falha = custo["falha_reforco"] + custo["falha_atraso"] + custo["falha_dano"]
    total = custo_esperado(inicial, pf, falha)
    i = int(total.argmin())
    custos = {"x": x, "inicial": inicial, "risco": pf * falha, "total": total, "falha": falha, "otimo": i, "n": n, "borda": i in (0, len(x) - 1)}

    # influência da dispersão: mantém a resistência média do terreno e troca o CV
    fs_t = np.array([q["FS"] for q in t.pontos]) * op.vies_media
    v_final = (final or t.pontos[-1])
    v_total = float(np.sqrt((1 + v_final["v_solo"] ** 2) * (1 + op.vies_cv ** 2) - 1))

    def fs_exigido(v):
        h = lambda ln: pi.form(pi.problema_confiabilidade(np.exp(ln) * t.acoes.S, v, 1.0, 0.0, t.acoes, p["distribuicao"])).beta - alvo
        try:
            return float(np.exp(optimize.brentq(h, .01, np.log(60), xtol=1e-4)))
        except (ValueError, RuntimeError):
            return float("inf")
    cvs, xv = np.round(np.arange(.05, .601, .05), 2), []
    for v in cvs:
        k = np.flatnonzero(fs_t >= fs_exigido(v))
        xv.append(x[k[0]] if len(k) else np.nan)
    ok = np.isfinite(xv)
    cv_lim = None
    alvo_fs = fs * op.vies_media
    if fs_exigido(.01) < alvo_fs < fs_exigido(.9):
        cv_lim = float(optimize.brentq(lambda v: min(fs_exigido(v), 1e3) - alvo_fs, .01, .9, xtol=1e-3))

    # textos
    m = lambda r: _menor(r, un, casas, ate)
    avisos = []
    if t.alvo.recuos:
        avisos.append(f"O índice de confiabilidade (β) volta a ficar abaixo do alvo em {', '.join(num(v, casas) for v in t.alvo.recuos[:6])} {un}: a ponta passa por "
                      "solo mais fraco. Não alongue a estaca sem refazer a conta.")
    if custos["borda"]:
        avisos.append("O menor custo caiu na borda da faixa de busca. O mínimo verdadeiro pode estar fora dela.")
    if p["custos_exemplo"]:
        avisos.append("Os custos são valores de exemplo, não preços de mercado. Troque pelos da sua obra.")
    concl = []
    if final:
        concl.append(f"Para o índice de confiabilidade (β) alvo de {num(alvo)}, o menor {nome_v} é {m(t.alvo)}, com fator de segurança (FS) previsto de {num(final['FS'])}.")
    else:
        concl.append(f"Nenhum {nome_v} até {num(ate, casas)} {un} atinge o índice de confiabilidade (β) alvo de {num(alvo)}. O maior valor obtido é {num(max(q['beta'] for q in t.pontos))}. "
                     + ("Aumente o diâmetro, reduza a carga por estaca ou aprofunde as sondagens." if p["variavel"] == "comprimento" else "Aumente o comprimento ou reduza a carga por estaca."))
    if t.norma.adotado is None:
        concl.append(f"O fator de segurança (FS) global de {num(fs, 1)} da NBR 6122 também não é atingido até {num(ate, casas)} {un}.")
    else:
        dif = t.diferenca
        s = f"O fator de segurança (FS) global de {num(fs, 1)} da NBR 6122 pede {m(t.norma)}"
        concl.append(s + ("." if dif is None else ", o mesmo valor." if abs(dif) < 1e-9 else
                          f": o projeto por confiabilidade {'aumenta' if dif > 0 else 'reduz'} o {nome_v} em {num(abs(dif), casas)} {un}."))
    if cv_lim is not None:
        concl.append(f"Neste alvo, a confiabilidade só reduz a estaca se o coeficiente de variação (CV) da resistência for menor que {num(cv_lim)}. O deste projeto é {num(v_total)}, "
                     f"que combina {num(v_final['v_solo'])} do solo com {num(op.vies_cv)} do método de cálculo.")
    o = t.pontos[i]
    concl.append(f"O menor custo total esperado ocorre com {num(x[i], casas)} {un}: R$ {num(total[i], 0)} por estaca, com probabilidade de falha (pf) de {fpf(pf[i])}.")
    exig = [r.adotado for r in (t.norma, t.alvo)]
    if None not in exig:
        z = max(exig)
        concl.append(f"Para atender à norma e ao alvo ao mesmo tempo, use {num(z, casas)} {un}."
                     + (" O ponto de menor custo não atende ao fator de segurança (FS) da norma, que continua obrigatório." if o["FS"] < fs - 1e-9 else ""))
    return Inverso(c, p, alvo, nome, fs, trechos, sim, custos, cv_lim, (cvs[ok], np.array(xv)[ok], v_total), avisos, concl)


def texto_simulacao(v: Inverso) -> str:
    s = v.simulacao
    return (f"{'Monte Carlo' if s.metodo == 'Monte Carlo' else 'Amostragem por importância'}, {num(s.n_simulacoes, 0)} simulações: índice de confiabilidade (β) de {num(s.beta)} "
            f"e probabilidade de falha (pf) de {fpf(s.pf)}")


def linhas_trechos(v: Inverso) -> list:
    _, _, un, k = v.rotulo
    out = []
    for t in v.trechos:
        if not t.pontos:
            continue
        ate = t.pontos[-1]["x"]
        q = t.em(t.alvo.adotado) or t.pontos[-1]
        dif = t.diferenca
        out.append([t.nome, num(t.acoes.S, 0), num(q["v_solo"], 3), *(_menor(r, un, k, ate) for r in (t.alvo, t.norma, t.caracteristica)),
                    "—" if dif is None else "igual" if abs(dif) < 1e-9 else f"{'+' if dif > 0 else '−'}{num(abs(dif), k)} {un}"])
    return out


CAB_TRECHOS = ["Sondagens", "Carga na estaca (kN)", "Coeficiente de variação (CV) do solo", "Pelo índice de confiabilidade (β) alvo", "Pelo fator de segurança (FS) global",
               "Pela resistência característica (Rk)", "Confiabilidade menos fator de segurança (FS)"]
CAB_VARREDURA = ["Resistência média (kN)", "Fator de segurança (FS)", "Índice de confiabilidade (β)", "Probabilidade de falha (pf)", "Custo inicial (R$)", "Risco (R$)", "Custo total esperado (R$)"]


def linhas_varredura(v: Inverso) -> list:
    k, c = v.rotulo[3], v.custos
    return [[num(q["x"], k), num(q["R"], 0), num(q["FS"]), num(q["beta"]), fpf(q["pf"]), num(c["inicial"][i], 0), num(c["risco"][i], 0), num(c["total"][i], 0)]
            for i, q in enumerate(v.todo.pontos)]


def para_tela(v: Inverso) -> dict:
    t, (_, Nome, un, k) = v.todo, v.rotulo
    ate = t.pontos[-1]["x"]
    c = v.custos
    marcas = {}
    for rot, x in (("alvo", t.alvo.adotado), ("norma", t.norma.adotado), ("ótimo", c["x"][c["otimo"]])):
        if x is not None:
            marcas.setdefault(int(np.argmin(abs(c["x"] - x))), []).append(rot)
    return {"numeros": [[_menor(t.alvo, un, k, ate), f"{Nome} pelo índice de confiabilidade (β) alvo de {num(v.beta_alvo)}"],
                        [_menor(t.norma, un, k, ate), f"{Nome} pelo fator de segurança (FS) global de {num(v.fs_norma, 1)}"],
                        [f"{num(c['x'][c['otimo']], k)} {un}", f"{Nome} de menor custo total esperado"]],
            "conclusao": v.conclusao, "avisos": v.avisos, "cabTrechos": CAB_TRECHOS, "trechos": linhas_trechos(v), "cabVarredura": [f"{Nome} ({un})", *CAB_VARREDURA],
            "varredura": linhas_varredura(v), "marcas": marcas,
            "simulacao": texto_simulacao(v) + f". O FORM (método avançado de confiabilidade de primeira ordem) deu {num(t.em(t.alvo.adotado)['beta'])}." if v.simulacao else "",
            "exato": f"Cruzamento exato por bisseção: {num(t.alvo.exato, k + 1)} {un}. O valor adotado é o primeiro da faixa de busca que atende." if t.alvo.adotado else "",
            "figuras": [{"chave": a, "legenda": b, "svg": s.decode("utf-8")[s.decode("utf-8").index("<svg"):]} for a, b, s in v.figuras("svg")]}
