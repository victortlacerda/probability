"""Da entrada da tela (JSON) aos resultados do comparador; usado pela tela, pelas exportações e pela memória de cálculo."""
from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass

import numpy as np
from scipy import stats

from geotecnia.exemplos_curso import EXEMPLOS
from geotecnia.modelos_fs import FAIXAS, FONTE_CORRELACAO, MODELOS, Modelo
from nucleo import CONJUNTO, Comparacao, Problema, Variavel, comparar, comparar_formas, fatores_parciais, n_necessario, pf_exata_R_S, superficie_2d
from nucleo.comparador import MAX_PEM
from nucleo.formula import FUNCOES

from ..cenarios_mc.analise import PROPRIA, SAIDA_PROPRIA, TIPOS, _n, ajustar_dados, importar_variaveis, modelo_proprio, variaveis_da_formula  # noqa: F401
from ..comum.formato import fpf, num
from . import figuras as fig
from . import siglas

NOMES = {"fosm": "Método de primeira ordem pela média (FOSM)", "pem": "Estimativas pontuais de Rosenblueth (PEM)", "form": "Método avançado de primeira ordem (FORM)",
         "monte_carlo": "Simulação de Monte Carlo"}
CURTOS = {"fosm": "FOSM", "pem": "PEM", "form": "FORM", "monte_carlo": "Monte Carlo"}
IMPORTANCIA = "Amostragem por importância"
FORMATOS = {"margem": "Margem de segurança: falha quando é menor que 0", "fs": "Fator de segurança (FS): falha quando é menor que 1"}
ALGORITMOS = {"hlrf": "Clássico (HL-RF)", "ihlrf": "Melhorado, com busca linear (iHL-RF)"}
DEMO = {"R": {"tipo": "lognormal", "media": 500, "cv": .30}, "S": {"tipo": "lognormal", "media": 350, "cv": .25}}
FORMAS_DEMO = {"R - S": lambda R, S: R - S, "R/S - 1": lambda R, S: R / S - 1, "ln R - ln S": lambda R, S: np.log(R) - np.log(S)}
PADRAO = {"versao": 1, "obra": "", "empresa": "", "autor": "", "local": "", "ficticio": False, "modelo": PROPRIA, "exemplo": "", "opcoes": {}, "formula": "", "tipo_g": "fs", "rotulos": {},
          "entradas": {}, "correlacao": [], "verificacao": "", "nominais": {}, "demo": DEMO, "tolerancia": .10, "algoritmo": "hlrf", "tempo": 5, "semente": 2026,
          "cv_ref": .02, "n_max": 2_000_000}


def projeto_do_curso(chave: str) -> dict:
    """Exemplo do curso como projeto da tela."""
    e = EXEMPLOS[chave]
    ent = {k: {"tipo": t, "media": m, "desvio": s, "modo": "desvio"} for k, (t, m, s) in e.variaveis.items()}
    ent |= {k: {"tipo": "fixo", "media": v, "cv": 0} for k, v in e.fixos.items()}
    ordem = {x.chave: ent[x.chave] for x in modelo_proprio(e.formula).entradas}
    return {**PADRAO, "obra": f"Exemplo do curso: {e.nome}", "exemplo": chave, "formula": e.formula.strip(), "tipo_g": "fs" if e.limite else "margem",
            "rotulos": {k: {"nome": a, "unidade": b} for k, (a, b) in e.rotulos.items()}, "entradas": ordem, "correlacao": [[a, b, r] for (a, b), r in e.correlacao.items()],
            "nominais": dict(e.nominais)}


def projeto_do_modelo(chave: str) -> dict:
    """Modelo da Fase 4 com os valores de partida."""
    m = MODELOS[chave]
    return {**PADRAO, "modelo": chave, "ficticio": True, "obra": f"Demonstração: {m.nome.lower()}", "opcoes": m.opcoes_padrao(),
            "entradas": {e.chave: {"tipo": e.tipo if e.cv else "fixo", "media": e.media, "cv": e.cv} for e in m.entradas}, "correlacao": [[a, b, r] for (a, b), r in m.correlacao.items()]}


def projeto_proprio() -> dict:
    v = {"R": ("lognormal", 1200, .30, "Resistência da estaca"), "G": ("normal", 450, .07, "Carga permanente"), "Q": ("gumbel", 150, .29, "Carga variável")}
    return {**PADRAO, "ficticio": True, "obra": "Demonstração: fórmula própria", "formula": "S = G + Q\nR - S", "tipo_g": "margem",
            "rotulos": {k: {"nome": x[3], "unidade": "kN"} for k, x in v.items()}, "entradas": {k: {"tipo": t, "media": m, "cv": c} for k, (t, m, c, _) in v.items()}}


def esquema() -> dict:
    """Modelos, exemplos e opções da tela."""
    mods = [{"chave": m.chave, "nome": m.nome, "descricao": m.descricao, "opcoes": [{"chave": o.chave, "nome": o.nome, "valores": o.valores, "ajuda": o.ajuda} for o in m.opcoes],
             "entradas": [{"chave": e.chave, "simbolo": e.simbolo, "nome": e.nome, "unidade": e.unidade, "grupo": e.grupo, "ajuda": e.ajuda, "quando": e.quando,
                           "faixa": FAIXAS[e.faixa][3] if e.faixa else "", "sugestao": FAIXAS[e.faixa][2] if e.faixa else None} for e in m.entradas],
             "verificacoes": [s for s, *_ in m.saidas] + ([CONJUNTO] if len(m.saidas) > 1 else []), "projeto": projeto_do_modelo(m.chave)} for m in MODELOS.values()]
    return {"modelos": mods, "exemplos": [{"chave": e.chave, "nome": e.nome, "descricao": e.texto, "projeto": projeto_do_curso(e.chave)} for e in EXEMPLOS.values()],
            "propria": {"chave": PROPRIA, "nome": "Fórmula própria", "descricao": "Escreva qualquer função de desempenho. As variáveis são reconhecidas sozinhas.", "opcoes": [], "entradas": [],
                        "verificacoes": [], "projeto": projeto_proprio()},
            "inicial": "cap4_sapata", "tipos": TIPOS, "formatos": FORMATOS, "algoritmos": ALGORITMOS, "funcoes": list(FUNCOES), "correlacao": FONTE_CORRELACAO,
            "siglas": siglas.SIGLAS, "simbolos": siglas.SIMBOLOS, "padrao": PADRAO}


# ------------------------------------------------------------------ entrada
def _variavel(d, rot, chave):
    """Número fixo ou Variavel, com a dispersão em coeficiente de variação (CV) ou em desvio padrão."""
    tipo, media = d.get("tipo", "fixo"), _n(d.get("media"), rot)
    if tipo not in TIPOS:
        raise ValueError(f"{rot}: distribuição desconhecida ({tipo}).")
    if tipo == "fixo":
        return media
    try:
        if d.get("modo") == "desvio":
            s = _n(d.get("desvio") or 0, f"{rot}, desvio padrão")
            if s < 0:
                raise ValueError("o desvio padrão não pode ser negativo.")
            return Variavel(tipo, media, desvio=s, nome=chave) if s else media
        cv = _n(d.get("cv") or 0, f"{rot}, coeficiente de variação (CV)")
        if cv < 0:
            raise ValueError("o coeficiente de variação (CV) não pode ser negativo.")
        if cv > 1.5:
            raise ValueError(f"coeficiente de variação (CV) de {num(cv)}. Informe em decimal, por exemplo 0,20 para 20%.")
        return Variavel(tipo, media, cv, nome=chave) if cv else media
    except ValueError as x:
        raise ValueError(str(x) if str(x).startswith(rot) else f"{rot}: {x}") from None


@dataclass
class Contexto:
    """Tudo o que a tela, as exportações e a memória precisam."""
    p: dict
    modelo: Modelo
    opcoes: dict
    entradas: list
    base: dict                  # chave -> número ou Variavel
    correlacao: dict
    verificacao: str
    problema: Problema
    r: Comparacao
    formas: list | None         # o próprio problema escrito de três modos, se for fator de segurança
    demo_vars: dict
    demo: list
    demo_beta: float            # β exato da demonstração
    fatores: list
    g_projeto: float            # g com os valores de projeto; tem de dar o limite
    avisos: list

    @property
    def aleatorias(self):
        return self.problema.nomes

    @property
    def limite(self):
        return self.problema.limite

    @property
    def e_fs(self):
        return self.limite == 1

    @property
    def correlacionado(self):
        return bool(self.correlacao)

    def por_chave(self, k):
        return next(e for e in self.entradas if e.chave == k)

    def simbolo(self, k):
        return self.por_chave(k).simbolo

    def rotulo(self, k):
        e = self.por_chave(k)
        return e.nome if e.nome == e.simbolo else f"{e.nome} ({e.simbolo})"

    @property
    def pesos(self) -> dict:
        """Parcela da incerteza de cada variável no ponto de projeto: α², ou γ² com correlação."""
        f = self.r.form
        return {} if f is None else {k: v ** 2 for k, v in f.gama.items()} if self.correlacionado else dict(f.importancia)

    @property
    def par(self):
        """As duas variáveis do gráfico: as de maior peso."""
        n = self.aleatorias
        return tuple(sorted(sorted(n, key=lambda k: -self.pesos.get(k, 0))[:2], key=n.index)) if len(n) > 1 else None


def analisar(entrada: dict) -> Contexto:
    """Valida a entrada e roda os métodos. Erros de dados saem como ValueError com mensagem em português."""
    p = {**PADRAO, **{k: v for k, v in entrada.items() if k in PADRAO}}
    if p["modelo"] == PROPRIA:
        m = modelo_proprio(str(p["formula"]), p["rotulos"])
    elif p["modelo"] in MODELOS:
        m = MODELOS[p["modelo"]]
    else:
        raise ValueError("Modelo desconhecido.")
    propria = m.chave == PROPRIA
    if p["tipo_g"] not in FORMATOS:
        raise ValueError("Escolha se a fórmula dá margem de segurança ou fator de segurança (FS).")
    if p["algoritmo"] not in ALGORITMOS:
        raise ValueError("Algoritmo desconhecido.")
    limite = 0.0 if propria and p["tipo_g"] == "margem" else 1.0
    op = {o.chave: p["opcoes"].get(o.chave, o.padrao) for o in m.opcoes}
    for o in m.opcoes:
        if op[o.chave] not in o.valores:
            raise ValueError(f"{o.nome}: opção desconhecida ({op[o.chave]}).")
    ativas = m.ativas(op)
    base, avisos, limites = {}, [], {}
    for e in ativas:
        rot = e.nome if e.nome == e.simbolo else f"{e.nome} ({e.simbolo})"
        v = _variavel(p["entradas"].get(e.chave) or {"tipo": e.tipo if e.cv else "fixo", "media": e.media, "cv": e.cv}, rot, e.chave)
        media = v.media if isinstance(v, Variavel) else v
        if e.minimo is not None and media < e.minimo or e.maximo is not None and media > e.maximo:
            raise ValueError(f"{rot}: {num(media)} está fora do intervalo aceito ({num(e.minimo or 0)} a {num(e.maximo) if e.maximo else 'sem limite'}).")
        if isinstance(v, Variavel) and m.chave == "estaca" and e.chave == "d":
            raise ValueError("O diâmetro da estaca deve ser valor fixo.")
        base[e.chave] = v
        if e.minimo is not None or e.maximo is not None:
            limites[e.chave] = (e.minimo, e.maximo)
    var = {k: v for k, v in base.items() if isinstance(v, Variavel)}
    if not var:
        raise ValueError("Defina pelo menos uma variável aleatória. Com todas fixas, não há probabilidade a calcular.")
    fixas = {k: v for k, v in base.items() if k not in var}
    cor = {}
    for a, b, r in p["correlacao"]:
        if a in var and b in var and a != b:
            r = _n(r or 0, f"Correlação entre {a} e {b}")
            if not -1 < r < 1:
                raise ValueError(f"Correlação entre {a} e {b}: use um valor entre -1 e 1, sem incluir os extremos.")
            if r:
                cor[a, b] = r
    saidas = [s for s, *_ in m.saidas]
    ver = SAIDA_PROPRIA if propria else p["verificacao"] if p["verificacao"] in [*saidas, *([CONJUNTO] if len(saidas) > 1 else [])] else saidas[-1] if len(saidas) == 1 else CONJUNTO

    p.update(tolerancia=_n(p["tolerancia"], "Diferença aceita no índice de confiabilidade (β)"), semente=_n(p["semente"], "Semente", True), tempo=_n(p["tempo"], "Tempo por avaliação"),
             cv_ref=_n(p["cv_ref"], "Precisão da referência"), n_max=_n(p["n_max"], "Máximo de simulações", True))
    if not .005 <= p["tolerancia"] <= 1:
        raise ValueError("Diferença aceita no índice de confiabilidade (β): use entre 0,005 e 1.")
    if p["semente"] < 0:
        raise ValueError("Semente: use um número inteiro positivo.")
    if p["tempo"] < 0:
        raise ValueError("Tempo por avaliação: use um valor positivo.")
    if not .005 <= p["cv_ref"] <= .1:
        raise ValueError("Precisão da referência: use entre 0,005 e 0,10.")
    if not 200_000 <= p["n_max"] <= 10_000_000:
        raise ValueError("Máximo de simulações: use entre 200.000 e 10.000.000.")

    def funcao(quais):
        def g(**v):
            v = {k: np.clip(x, *limites[k]) if k in limites else x for k, x in v.items()}
            with np.errstate(all="ignore"):
                d = m.calcular({**fixas, **v}, op)
            x = [np.asarray(d[s], float) for s in quais]
            return np.minimum.reduce(np.broadcast_arrays(*x)) if len(x) > 1 else x[0]
        return g
    usadas = saidas if ver == CONJUNTO else [ver]
    try:
        prob = Problema(funcao(usadas), var, cor or None, limite)
        modos = [Problema(funcao([s]), var, cor or None, limite) for s in saidas] if ver == CONJUNTO else []
    except ValueError as x:
        raise ValueError(f"Correlações: {x}") from None
    r = comparar(prob, p["tolerancia"], p["algoritmo"], p["semente"], p["cv_ref"], n_max=p["n_max"], modos=modos)
    avisos += r.avisos
    if ver == CONJUNTO:
        avisos.append("O conjunto falha se qualquer verificação falhar. O método avançado de primeira ordem (FORM) só enxerga o modo de falha mais próximo, e por isso pode dar probabilidade de falha (pf) menor que a real.")
    if propria:
        neg = [k for k, v in var.items() if v.tipo == "normal" and v.media > 0 and v.cdf(0) > .01 and not p["exemplo"]]
        if neg:
            avisos.append(f"Com distribuição normal, {', '.join(neg)} pode assumir valores negativos em mais de 1% dos casos. Se isso não tem sentido físico, use a lognormal.")

    formas = None
    if limite == 1:
        g = funcao(usadas)
        formas = comparar_formas(var, {"FS - 1": lambda **k: g(**k) - 1, "ln FS": lambda **k: np.log(g(**k)), "1 - 1/FS": lambda **k: 1 - 1 / g(**k)}, cor or None)
    dem = {k: _variavel((p["demo"] or DEMO).get(k) or DEMO[k], {"R": "Resistência (R) da demonstração", "S": "Solicitação (S) da demonstração"}[k], k) for k in "RS"}
    if not all(isinstance(v, Variavel) and v.media > 0 for v in dem.values()):
        raise ValueError("Na demonstração, a resistência (R) e a solicitação (S) precisam de média e de dispersão positivas.")
    demo = comparar_formas(dem, FORMAS_DEMO)

    fatores, g_proj = [], np.nan
    if r.form is not None:
        nom = {k: _n(v, f"Valor nominal de {k}") for k, v in p["nominais"].items() if k in var and str(v).strip() != ""}
        for k, v in nom.items():
            if v <= 0:
                raise ValueError(f"Valor nominal de {k}: use um valor positivo.")
        ang = [e.chave for e in ativas if e.chave in var and e.unidade.strip().lower() in ("graus", "grau", "°") and 0 < r.form.x_estrela[e.chave] < 89 and 0 < nom.get(e.chave, var[e.chave].media) < 89]
        fatores = fatores_parciais(prob, r.form, nom, ang)
        volta = {f.nome: float(np.degrees(np.arctan(f.fator * np.tan(np.radians(f.nominal))))) if f.tangente else f.fator * f.nominal for f in fatores}
        g_proj = float(funcao(usadas)(**volta))
    return Contexto(p, m, op, ativas, base, cor, ver, prob, r, formas, dem, demo, float(-stats.norm.ppf(pf_exata_R_S(dem["R"], dem["S"]))), fatores, g_proj, list(dict.fromkeys(avisos)))


# ------------------------------------------------------------------ textos e tabelas
def b3(v, casas=3):
    return "–" if v is None or not np.isfinite(v) else num(v, casas)


def sinal(v, casas=3):
    return "–" if v is None or not np.isfinite(v) else ("+" if v > 0 else "-" if v < 0 else "") + num(abs(v), casas)


def pf_texto(pf):
    if pf is None:
        return "–"
    return "zero" if pf == 0 else fpf(pf) if pf < 1 else "100%"


def erro_pf_texto(e):
    """Erro relativo da pf: porcentagem se for pequeno, "N vezes maior" se for grande."""
    if e is None:
        return "–"
    r = 1 + e
    if .5 < r < 2:
        return f"{'+' if e > 0 else '-' if e < 0 else ''}{num(100 * abs(e), 1)}%"
    if r <= 0:
        return "zero no lugar de um valor positivo"
    v, lado = (r, "maior") if r > 1 else (1 / r, "menor")
    if v >= 1e6:
        return f"mais de 1 milhão de vezes {lado}"
    return f"{num(float(f'{v:.2g}'), 1 if v < 10 else 0)} vezes {lado}"


def duracao(minutos):
    if minutos < 1:
        return f"{num(60 * minutos, 0)} s"
    if minutos < 120:
        return f"{num(minutos, 0)} min"
    h = minutos / 60
    if h < 48:
        return f"{num(h, 1)} h"
    d = h / 24
    return f"{num(d, 0)} dias" if d < 730 else f"{num(d / 365, 0)} anos"


def nome_metodo(c, x):
    return IMPORTANCIA if x.chave == "monte_carlo" and c.r.referencia is not c.r.monte_carlo else NOMES[x.chave]


def situacao(x):
    if x.chave == "monte_carlo":
        return "Referência"
    return "Não calculado" if x.beta is None else "Sem referência" if x.suficiente is None else "Suficiente" if x.suficiente else "Insuficiente"


def tabela(c: Contexto) -> list:
    """Linhas da comparação: método, β, pf, erro β, erro pf, avaliações, tempo, situação."""
    out = [[nome_metodo(c, x), b3(x.beta), pf_texto(x.pf), sinal(x.erro_beta), erro_pf_texto(x.erro_pf), num(x.n_avaliacoes, 0) if x.n_avaliacoes else "–",
            duracao(x.n_avaliacoes * c.p["tempo"]) if x.n_avaliacoes else "–", situacao(x)] for x in c.r.linhas]
    n = n_minimo(c)
    if n:
        out.append(["Monte Carlo com o mínimo de simulações", "–", "–", "–", "±10% (erro padrão)", num(n, 0), duracao(n * c.p["tempo"]), "Estimativa"])
    return out


def n_minimo(c):
    """Simulações para a pf ter coeficiente de variação (CV) de 10%."""
    return n_necessario(c.r.referencia.pf, .1) if 0 < c.r.referencia.pf < 1 else None


def melhor(c: Contexto):
    """Método aproximado suficiente com menos avaliações."""
    ok = [x for x in c.r.linhas if x.suficiente]
    return min(ok, key=lambda x: x.n_avaliacoes) if ok else None


def parcelas(c: Contexto) -> list:
    """Origem do erro do FOSM."""
    q = c.r.parcelas
    if not q:
        return []
    return [["Trocar a função por uma reta no ponto das médias", sinal(q["linearizacao"])], ["Ignorar a distribuição das variáveis", sinal(q["distribuicao"])],
            ["Curvatura da superfície de falha, que o FORM também ignora", sinal(q["curvatura"])], ["Soma: erro do FOSM", sinal(sum(q[k] for k in ("linearizacao", "distribuicao", "curvatura")))]]


def conclusao(c: Contexto) -> list:
    r, ref, out = c.r, c.r.referencia, []
    nome = "simulação de Monte Carlo" if ref is r.monte_carlo else "amostragem por importância"
    if ref.pf == 0:
        return ["A simulação não encontrou nenhuma falha, e o método avançado de primeira ordem (FORM) não achou o ponto de projeto. Não há referência para comparar os métodos. Aumente o máximo de simulações."]
    out.append(f"A referência é a {nome}: índice de confiabilidade (β) de {num(ref.beta)} e probabilidade de falha (pf) de {pf_texto(ref.pf)}.")
    m = melhor(c)
    if m:
        out.append(f"Neste problema, o método suficiente mais barato é o {CURTOS[m.chave]}, com {num(m.n_avaliacoes, 0)} avaliações da função e diferença de {sinal(m.erro_beta)} no índice de confiabilidade (β). "
                   f"O critério é uma diferença de até {num(r.tolerancia)}.")
    else:
        out.append(f"Nenhum método aproximado ficou a menos de {num(r.tolerancia)} da referência no índice de confiabilidade (β). Use a simulação.")
    for x in r.linhas:
        if x.suficiente is False:
            lado = "a favor da segurança, porque exagera a probabilidade de falha (pf)" if x.erro_beta < 0 else "contra a segurança, porque a probabilidade de falha (pf) sai menor que a real"
            out.append(f"O {CURTOS[x.chave]} não basta: a diferença no índice de confiabilidade (β) é de {sinal(x.erro_beta)}. O erro é {lado}.")
    q = r.parcelas
    if q and not r["fosm"].suficiente:
        k = max(("linearizacao", "distribuicao", "curvatura"), key=lambda i: abs(q[i]))
        out.append("A maior parte do erro do FOSM vem de " + {"linearizacao": "trocar a função por uma reta no ponto das médias, longe da região de falha.",
                                                             "distribuicao": "usar só a média e o desvio padrão, sem olhar a distribuição das variáveis.",
                                                             "curvatura": "uma superfície de falha muito curva, que nenhuma aproximação por reta representa bem."}[k])
    w = c.pesos
    if w:
        k = max(w, key=w.get)
        out.append(f"A variável que mais pesa na incerteza é {c.rotulo(k)}, com {num(100 * w[k], 0)}% do total.")
    return out


def tabela_curso(c: Contexto) -> dict | None:
    """Slide × conferido × app, quando a entrada é um exemplo do curso sem alteração."""
    e = EXEMPLOS.get(c.p["exemplo"])
    if not e:
        return None
    b = projeto_do_curso(e.chave)
    lim = lambda q: (str(q["formula"]).split(), q["tipo_g"], {k: (float(v.media), float(v.desvio), v.tipo) if isinstance(v, Variavel) else float(v) for k, v in q["_b"].items()}, q["_c"])
    ref = {k: _variavel(b["entradas"][k], k, k) for k in b["entradas"]}
    igual = lim({**c.p, "_b": c.base, "_c": c.correlacao}) == lim({**b, "_b": ref, "_c": dict(e.correlacao)})
    if not igual:
        return None
    ks = [k for k in ("fosm", "pem", "form") if k in e.slide or k in e.conferido]
    return {"fonte": e.fonte, "nota": e.nota, "linhas": [[CURTOS[k], b3(e.slide.get(k)), b3(e.conferido.get(k)), b3(c.r[k].beta)] for k in ks]}


def tabela_sensibilidade(c: Contexto) -> list:
    """Variável, papel, α² (e γ² com correlação) e parcela na variância pelo FOSM, da maior para a menor."""
    f = c.r.form
    if f is None:
        return []
    pap = {x.nome: x.papel for x in c.fatores}
    ct = c.r.fosm.contribuicao
    pct = lambda v: f"{num(100 * v, 1)}%"
    return [[c.rotulo(k), pap[k].capitalize(), pct(f.importancia[k]), *([pct(f.gama[k] ** 2)] if c.correlacionado else []), pct(ct[k])] for k in sorted(c.pesos, key=lambda k: -c.pesos[k])]


def tabela_fatores(c: Contexto) -> list:
    out = []
    for f in c.fatores:
        e = c.por_chave(f.nome)
        u = f" {e.unidade}" if e.unidade else ""
        d = 3 if abs(f.nominal) < 10 else 2
        if f.fator <= 0:  # sinais opostos: a razão não tem sentido como fator
            out.append([c.rotulo(f.nome), f.papel.capitalize(), num(f.nominal, d) + u, num(f.projeto, d) + u, "não se aplica", "–"])
            continue
        out.append([c.rotulo(f.nome), f.papel.capitalize(), num(f.nominal, d) + u, num(f.projeto, d) + u, num(f.fator, 3) + (" na tangente" if f.tangente else ""),
                    num(f.divisor, 3) + (" na tangente" if f.tangente else "") if f.papel == "resistência" else "–"])
    return out


def nota_fatores(c: Contexto) -> list:
    if not c.fatores:
        return ["Sem ponto de projeto, não há fatores parciais."]
    alvo = "fator de segurança (FS) igual a 1" if c.e_fs else "margem de segurança igual a 0"
    out = [f"Com os fatores aplicados aos valores nominais, a função dá {num(round(c.g_projeto, 3) + 0.0, 3)}. O esperado é {alvo}: o projeto fica exatamente no limite da falha.",
           f"Um projeto que atende a esses fatores tem índice de confiabilidade (β) de {num(c.r.form.beta)}, para estas mesmas incertezas. Outro terreno, com outra dispersão, dá outros fatores."]
    sem = [c.simbolo(f.nome) for f in c.fatores if str(c.p["nominais"].get(f.nome, "")).strip() == ""]
    if sem:
        out.append(f"Sem valor nominal informado, foi usada a média em: {', '.join(sem)}. As normas pedem valores característicos ou nominais, que costumam ser mais conservadores que a média.")
    neg = [c.simbolo(f.nome) for f in c.fatores if f.fator <= 0]
    if neg:
        out.append(f"O fator não se aplica a {', '.join(neg)}: o valor nominal e o do ponto de projeto têm sinais opostos.")
    inv = [c.simbolo(f.nome) for f in c.fatores if f.fator > 0 and (f.papel == "resistência") == (f.fator > 1.0005) and abs(f.fator - 1) > .0005]
    if inv:
        out.append(f"Fator do lado contrário ao esperado em: {', '.join(inv)}. Isso acontece quando a variável pesa pouco e o ponto de projeto fica perto da mediana, que na lognormal é menor que a média, "
                   "quando há correlação com outra variável ou quando o valor nominal já é conservador.")
    return out


def tabela_formas(formas) -> list:
    return [[f"g = {f.nome}", b3(f.fosm), b3(f.pem), b3(f.form)] for f in formas]


def faixa(formas, m):
    v = [getattr(f, m) for f in formas if getattr(f, m) is not None]
    return (min(v), max(v)) if v else None


def texto_invariancia(formas) -> str:
    a, b = faixa(formas, "fosm"), faixa(formas, "form")
    if not a or not b:
        return "Parte dos métodos não pôde ser calculada nestas formas."
    t = f"A falha é a mesma nas três formas. O FOSM dá índice de confiabilidade (β) de {num(a[0], 3)} a {num(a[1], 3)}"
    return t + (f", e o FORM dá {num(b[0], 3)} em todas." if b[1] - b[0] < 5e-4 else f", e o FORM, de {num(b[0], 3)} a {num(b[1], 3)}.")


# ------------------------------------------------------------------ plano do ponto de projeto
def plano(c: Contexto, a: str | None = None, b: str | None = None) -> dict | None:
    """Superfície de falha e iterações no plano de duas variáveis do espaço normal padrão."""
    f, n = c.r.form, c.aleatorias
    if f is None or len(n) < 2:
        return None
    if a not in n or b not in n or a == b:
        a, b = c.par
    i, j = n.index(a), n.index(b)
    corte = len(n) > 2
    H, us = f.historico_u, f.u_estrela
    U = H[:, [i, j]]
    beta = abs(f.beta)
    alc = float(np.clip(1.15 * np.abs(U).max(), max(3.5, 1.35 * beta), 2.2 * max(beta, 3)))
    s = superficie_2d(c.problema, i, j, us if corte else None, alc)
    X = c.problema.nataf.u_para_x(H)
    nomes = [c.simbolo(a), c.simbolo(b)]
    linhas, areas = fig.contornos(s)
    grad = f.historico_grad[:, [i, j]]
    d = {"par": [a, b], "simbolos": nomes, "alcance": alc, "linhas": linhas, "areas": areas, "corte": corte, "beta": f.beta, "raio": float(np.hypot(us[i], us[j])),
         "estrela": [float(us[i]), float(us[j])], "residuo": [bool(np.any(c.problema.nataf.R0[q, :q])) for q in (i, j)], "limite": c.limite, "algoritmo": f.algoritmo,
         "trilha": [{"u": [float(v) for v in U[k]], "G": float(f.historico_G[k]), "grad": [float(v) for v in grad[k]], "beta": float(np.linalg.norm(H[k])),
                     "x": [float(X[k, i]), float(X[k, j])]} for k in range(len(H))]}
    d["quadros"] = _quadros(d, c)
    return d


def _quadros(d, c):
    """Quadros da animação, com a explicação de cada um."""
    t, out, corte = d["trilha"], [], d["corte"]
    ult = len(t) - 1
    coord = lambda q: f"({num(q['u'][0])}; {num(q['u'][1])})"
    gn = "FS - 1" if c.e_fs else "g"
    for k in range(ult):
        ini = "Ponto de partida: a origem, onde cada variável está na sua mediana. " if k == 0 else ""
        if not corte:
            out.append({"k": k, "fase": "reta", "texto": f"{ini}Iteração {k + 1}, ponto {coord(t[k])}, com {gn} = {_curto(t[k]['G'])}. "
                        "A superfície de falha é trocada por uma reta (tracejada), calculada com o valor da função e com as derivadas neste ponto."})
        busca = "O algoritmo melhorado anda só parte do caminho quando o passo inteiro piora a solução. " if d["algoritmo"] == "ihlrf" else ""
        out.append({"k": k + 1, "fase": "passo", "texto": f"{ini if corte else ''}Iteração {k + 1}: o novo ponto {coord(t[k + 1])} é o mais próximo da origem sobre a {'aproximação linear' if corte else 'reta'}, a {num(t[k + 1]['beta'], 3)} dela. {busca}"
                    f"Nele, {gn} = {_curto(t[k + 1]['G'])}."})
    fim = f"Convergiu: o ponto de projeto {coord({'u': d['estrela']})} está sobre a superfície de falha e é o mais próximo da origem. "
    fim += f"A distância até a origem é o índice de confiabilidade (β) de {num(abs(d['beta']), 3)}." if not corte else \
        f"Neste corte, a distância é {num(d['raio'], 3)}; somando as outras variáveis, chega ao índice de confiabilidade (β) de {num(abs(d['beta']), 3)}."
    if d["beta"] < 0:
        fim += " O índice é negativo porque a origem já está na região de falha."
    out.append({"k": ult, "fase": "fim", "texto": fim})
    return out


def _curto(v):
    a = abs(v)
    return "0" if a < 5e-6 else num(v, 1 if a >= 100 else 3 if a >= .01 else 5)


def tabela_iteracoes(c: Contexto) -> tuple:
    """Cabeçalho e linhas: ponto físico, g e distância à origem em cada iteração."""
    f = c.r.form
    X = c.problema.nataf.u_para_x(f.historico_u)
    cab = ["Iteração", *[c.simbolo(k) for k in c.aleatorias], "FS - 1" if c.e_fs else "g", "Distância à origem"]
    return cab, [[str(k), *[num(v, 3 if abs(v) < 100 else 1) for v in X[k]], _curto(f.historico_G[k]), num(np.linalg.norm(f.historico_u[k]), 4)] for k in range(len(X))]


def para_tela(c: Contexto) -> dict:
    """Tudo o que a tela mostra."""
    def svg(k):
        t = figura(c, k, "svg").decode("utf-8")
        return t[t.index("<svg"):]
    tem = c.r.form is not None
    figs = {k: svg(k) for k in ["comparacao", "invariancia", *(["convergencia", "pesos"] if tem else []), *(["formas"] if c.formas else [])]}
    ref, icp = c.r.referencia, c.r.referencia.ic
    ponto = [[c.rotulo(k), num(c.base[k].media, 3 if c.base[k].media < 10 else 2), num(c.r.form.x_estrela[k], 3 if abs(c.r.form.x_estrela[k]) < 10 else 2), num(u, 3), c.por_chave(k).unidade or "–"]
             for k, u in zip(c.aleatorias, c.r.form.u_estrela)] if tem else []
    ci, li = tabela_iteracoes(c) if tem else ([], [])
    return {"conclusao": conclusao(c), "avisos": c.avisos, "tabela": tabela(c), "figuras": figs, "parcelas": parcelas(c), "curso": tabela_curso(c), "verificacao": c.verificacao,
            "observacoes": [f"{CURTOS[x.chave]}: {x.aviso}" for x in c.r.linhas if x.aviso],
            "referencia": [["Como foi calculada", IMPORTANCIA if ref is not c.r.monte_carlo else NOMES["monte_carlo"]], ["Simulações", num(ref.n_simulacoes, 0)],
                           ["Intervalo de 95% do índice de confiabilidade (β)", " a ".join(b3(v) for v in c.r.ic_beta)],
                           ["Intervalo de 95% da probabilidade de falha (pf)", " a ".join(f"{100 * v:.3g}%".replace(".", ",") for v in icp)],
                           ["Coeficiente de variação (CV) da estimativa da pf", num(ref.cv_pf, 3) if np.isfinite(ref.cv_pf) else "sem falhas"]],
            "plano": plano(c), "variaveis": [[k, c.rotulo(k)] for k in c.aleatorias], "ponto": ponto, "iteracoes": {"cab": ci, "linhas": li},
            "sensibilidade": tabela_sensibilidade(c), "correlacionado": c.correlacionado, "demo": tabela_formas(c.demo), "demo_texto": texto_invariancia(c.demo),
            "demo_exato": num(c.demo_beta, 3), "formas": tabela_formas(c.formas) if c.formas else None, "formas_texto": texto_invariancia(c.formas) if c.formas else "",
            "fatores": tabela_fatores(c), "fatores_nota": nota_fatores(c), "max_pem": MAX_PEM}


def figura(c: Contexto, k: str, formato="png", par=(None, None)) -> bytes:
    f = {"comparacao": lambda: (fig.comparacao, [(CURTOS[x.chave] if not (x.chave == "monte_carlo" and c.r.referencia is not c.r.monte_carlo) else "Importância", x.beta, x.n_avaliacoes, x.suficiente) for x in c.r.linhas],
                                c.r.ic_beta, c.r.referencia.beta, c.r.tolerancia, n_minimo(c)),
         "invariancia": lambda: (fig.formas, c.demo, c.demo_beta), "formas": lambda: (fig.formas, c.formas, c.r.referencia.beta),
         "convergencia": lambda: (fig.convergencia, [float(np.linalg.norm(u)) for u in c.r.form.historico_u], abs(c.r.form.beta)),
         "pesos": lambda: (fig.pesos, [(c.rotulo(a), v, c.r.fosm.contribuicao[a]) for a, v in sorted(c.pesos.items(), key=lambda t: -t[1])], c.correlacionado),
         "plano": lambda: (fig.plano, plano(c, *par))}[k]()
    return fig.salvar(*f, formato=formato)


# ------------------------------------------------------------------ exportação
def resultados_csv(c: Contexto) -> bytes:
    """Comparação, ponto de projeto, pesos e fatores em CSV: ponto e vírgula e vírgula decimal."""
    v = lambda x: "" if x is None or not np.isfinite(x) else f"{x:.8g}".replace(".", ",")
    b = io.StringIO()
    w = csv.writer(b, delimiter=";", lineterminator="\r\n")
    w.writerow(["metodo", "beta", "pf", "erro_beta", "erro_relativo_pf", "avaliacoes", "situacao"])
    for x in c.r.linhas:
        w.writerow([nome_metodo(c, x), v(x.beta), v(x.pf), v(x.erro_beta), v(x.erro_pf), x.n_avaliacoes, situacao(x)])
    if c.r.form is not None:
        w.writerow([])
        w.writerow(["variavel", "papel", "media", "desvio_padrao", "distribuicao", "nominal", "ponto_de_projeto", "u", "alfa2", "gama2", "fator", "fator_na_tangente"])
        for f, u in zip(c.fatores, c.r.form.u_estrela):
            q = c.base[f.nome]
            w.writerow([f.nome, f.papel, v(q.media), v(q.desvio), q.tipo, v(f.nominal), v(f.projeto), v(u), v(c.r.form.importancia[f.nome]), v(c.r.form.gama[f.nome] ** 2), v(f.fator), "sim" if f.tangente else "não"])
    return ("\ufeff" + b.getvalue()).encode("utf-8")


def configuracao(c: Contexto) -> bytes:
    """Projeto em JSON: abrir no app repete a análise."""
    return json.dumps(c.p, ensure_ascii=False, indent=1).encode("utf-8")
