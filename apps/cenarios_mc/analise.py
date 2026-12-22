"""Da entrada da tela (JSON) aos resultados; usado pela tela, pelas exportações e pela memória de cálculo."""
from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass

import numpy as np
from scipy import stats

from geotecnia.estaqueamento import _numero, vies_sugerido
from geotecnia.modelos_fs import FAIXAS, FONTE_CORRELACAO, MODELOS, Entrada, Modelo
from nucleo import CONJUNTO, Cenario, Formula, Motor, Variavel, ajustar
from nucleo.formula import FUNCOES

from ..comum.formato import fpf, num
from . import figuras as fig
from . import siglas

PROPRIA = "propria"
TIPOS = {"fixo": "Valor fixo", "normal": "Normal", "lognormal": "Lognormal", "gumbel": "Gumbel (máximos)", "uniforme": "Uniforme",
         "triangular": "Triangular simétrica", "gama": "Gama", "weibull": "Weibull"}
ACOES = {"fixar": "fixar em", "media": "média igual a", "vezes": "multiplicar a média por", "cv": "CV igual a"}
SAIDA_PROPRIA = "Fator de segurança"
FORMULA_EXEMPLO = "R = qp * Ap + fs * U * L\nS = G + Q\nFS = R / S"
CSV_MAX = 100_000
PADRAO = {"versao": 1, "obra": "", "empresa": "", "autor": "", "local": "", "ficticio": False, "modelo": "sapata", "opcoes": {}, "formula": "", "rotulos": {},
          "entradas": {}, "correlacao": [], "cenarios": [], "fs_min": {}, "beta_alvo": 3.0, "semente": 2026, "n_inicial": 10_000, "n_max": 500_000,
          "cv_alvo": .10}


def modelo_proprio(texto: str, rotulos: dict | None = None) -> Modelo:
    """Modelo criado a partir da fórmula do usuário."""
    f = Formula(texto)
    r = rotulos or {}
    ent = tuple(Entrada(v, v, str((r.get(v) or {}).get("nome") or v), str((r.get(v) or {}).get("unidade") or ""), 1.0, minimo=None) for v in f.variaveis)

    def calcular(v, _o):
        d = f.avaliar(**v)
        return {**d, SAIDA_PROPRIA: d["FS"]}
    return Modelo(PROPRIA, "Fórmula própria", "Fórmula do fator de segurança (FS) escrita pelo usuário.", (), ent, ((SAIDA_PROPRIA, 1.5, "informado pelo usuário"),), calcular,
                  limitacoes=("A fórmula foi escrita pelo usuário e não foi conferida pelo programa.",))


def exemplo(chave: str = "sapata") -> dict:
    """Projeto de demonstração de um modelo, com dados inventados."""
    p = {**PADRAO, "modelo": chave, "ficticio": True}
    if chave == PROPRIA:
        val = {"qp": ("lognormal", 2500, .25), "Ap": ("fixo", .126, 0), "fs": ("lognormal", 40, .2), "U": ("fixo", 1.257, 0), "L": ("fixo", 12, 0),
               "G": ("normal", 300, .07), "Q": ("gumbel", 90, .29)}
        nomes = {"qp": ("Resistência unitária de ponta", "kPa"), "Ap": ("Área da ponta", "m²"), "fs": ("Atrito lateral unitário", "kPa"), "U": ("Perímetro", "m"),
                 "L": ("Comprimento", "m"), "G": ("Carga permanente", "kN"), "Q": ("Carga variável", "kN")}
        return {**p, "obra": "Demonstração: fórmula própria", "formula": FORMULA_EXEMPLO, "rotulos": {k: {"nome": a, "unidade": b} for k, (a, b) in nomes.items()},
                "entradas": {k: {"tipo": t, "media": m, "cv": c} for k, (t, m, c) in val.items()}, "fs_min": {SAIDA_PROPRIA: 2.0},
                "cenarios": [{"nome": "Carga máxima", "mudancas": [["G", "vezes", 1.1], ["Q", "vezes", 1.5]]}, {"nome": "Solo pessimista", "mudancas": [["qp", "vezes", .75], ["fs", "vezes", .75]]}]}
    m = MODELOS[chave]
    op = m.opcoes_padrao()
    ativas = {e.chave for e in m.ativas(op)}
    return {**p, "obra": f"Demonstração: {m.nome.lower()}", "opcoes": op,
            "entradas": {e.chave: {"tipo": e.tipo if e.cv else "fixo", "media": e.media, "cv": e.cv} for e in m.entradas},
            "correlacao": [[a, b, r] for (a, b), r in m.correlacao.items()], "fs_min": {s: v for s, v, _ in m.saidas},
            "cenarios": [{"nome": n, "mudancas": [list(x) for x in mu]} for n, mu in m.cenarios if any(x[0] in ativas for x in mu)]}


def esquema() -> dict:
    """Modelos e opções da tela."""
    mods = [{"chave": m.chave, "nome": m.nome, "descricao": m.descricao,
             "opcoes": [{"chave": o.chave, "nome": o.nome, "valores": o.valores, "ajuda": o.ajuda} for o in m.opcoes],
             "entradas": [{"chave": e.chave, "simbolo": e.simbolo, "nome": e.nome, "unidade": e.unidade, "grupo": e.grupo, "ajuda": e.ajuda, "quando": e.quando,
                           "faixa": FAIXAS[e.faixa][3] if e.faixa else "", "sugestao": FAIXAS[e.faixa][2] if e.faixa else None} for e in m.entradas],
             "saidas": [{"nome": s, "min": v, "norma": n} for s, v, n in m.saidas], "exemplo": exemplo(m.chave)} for m in MODELOS.values()]
    mods.append({"chave": PROPRIA, "nome": "Fórmula própria", "descricao": "Escreva qualquer fórmula de fator de segurança (FS). As variáveis são reconhecidas sozinhas.",
                 "opcoes": [], "entradas": [], "saidas": [{"nome": SAIDA_PROPRIA, "min": 1.5, "norma": "informado pelo usuário"}], "exemplo": exemplo(PROPRIA)})
    return {"modelos": mods, "tipos": TIPOS, "acoes": ACOES, "propria": PROPRIA, "conjunto": CONJUNTO, "funcoes": list(FUNCOES), "max_cenarios": fig.MAX_CENARIOS,
            "correlacao": FONTE_CORRELACAO, "siglas": siglas.SIGLAS, "simbolos": siglas.SIMBOLOS, "padrao": PADRAO}


def variaveis_da_formula(d) -> dict:
    return {"variaveis": Formula(str(d.get("formula", ""))).variaveis}


def _n(v, nome, inteiro=False):
    try:
        x = _numero(v.replace(".", "") if inteiro and isinstance(v, str) else v)
        if not np.isfinite(x):
            raise ValueError
    except (ValueError, TypeError, AttributeError):
        raise ValueError(f"{nome}: valor inválido ({v}).") from None
    return int(round(x)) if inteiro else float(x)


@dataclass
class Contexto:
    """Tudo o que a tela, as exportações e a memória precisam."""
    p: dict
    modelo: Modelo
    opcoes: dict
    entradas: list            # Entrada ativas
    base: dict                # chave -> número ou Variavel
    correlacao: dict
    cenarios: list
    resultados: list
    fs_min: dict
    motor: Motor
    avisos: list

    @property
    def verificacoes(self):
        return list(self.resultados[0].saidas)

    @property
    def principal(self):
        """Verificação mostrada primeiro: o conjunto, se houver mais de uma."""
        return self.verificacoes[-1]

    @property
    def critica(self):
        """Verificação isolada com a maior pf no caso base."""
        return max(self.fs_min, key=lambda s: self.resultados[0].saidas[s].pf)

    @property
    def beta_alvo(self):
        return self.p["beta_alvo"]

    def por_chave(self, k) -> Entrada:
        return next(e for e in self.entradas if e.chave == k)

    def rotulo(self, k) -> str:
        e = self.por_chave(k)
        return e.nome if e.nome == e.simbolo else f"{e.nome} ({e.simbolo})"

    def serie(self, verif):
        return [(r.nome, r.saidas[verif]) for r in self.resultados]

    def figura(self, chave, verif, cenario=0, formato="png"):
        s = self.resultados[cenario].saidas[verif]
        f = {"acumuladas": (fig.acumuladas, self.serie(verif)), "betas": (fig.betas, self.serie(verif), self.beta_alvo), "histograma": (fig.histograma, s),
             "acumulada": (fig.acumulada, s), "tornado": (fig.tornado, s, self.rotulo), "postos": (fig.postos, s, self.rotulo),
             "convergencia": (fig.convergencia, s, self.motor.cv_alvo)}[chave]
        return fig.salvar(*f, formato=formato)


def analisar(entrada: dict) -> Contexto:
    """Valida a entrada e simula. Erros de dados saem como ValueError com mensagem em português."""
    p = {**PADRAO, **{k: v for k, v in entrada.items() if k in PADRAO}}
    if p["modelo"] == PROPRIA:
        m = modelo_proprio(str(p["formula"]), p["rotulos"])
    elif p["modelo"] in MODELOS:
        m = MODELOS[p["modelo"]]
    else:
        raise ValueError("Modelo desconhecido.")
    op = {o.chave: p["opcoes"].get(o.chave, o.padrao) for o in m.opcoes}
    for o in m.opcoes:
        if op[o.chave] not in o.valores:
            raise ValueError(f"{o.nome}: opção desconhecida ({op[o.chave]}).")
    ativas = m.ativas(op)
    chaves = {e.chave for e in ativas}
    base, avisos = {}, []
    for e in ativas:
        rot = e.nome if e.nome == e.simbolo else f"{e.nome} ({e.simbolo})"
        d = p["entradas"].get(e.chave) or {"tipo": e.tipo if e.cv else "fixo", "media": e.media, "cv": e.cv}
        tipo, media = d.get("tipo", "fixo"), _n(d.get("media"), rot)
        if tipo not in TIPOS:
            raise ValueError(f"{rot}: distribuição desconhecida ({tipo}).")
        if e.minimo is not None and media < e.minimo or e.maximo is not None and media > e.maximo:
            raise ValueError(f"{rot}: {num(media)} está fora do intervalo aceito ({num(e.minimo or 0)} a {num(e.maximo) if e.maximo else 'sem limite'}).")
        cv = _n(d.get("cv") or 0, f"{rot}, coeficiente de variação (CV)")
        if cv < 0:
            raise ValueError(f"{rot}: o coeficiente de variação (CV) não pode ser negativo.")
        if cv > 1.5:
            raise ValueError(f"{rot}: coeficiente de variação (CV) de {num(cv)}. Informe em decimal, por exemplo 0,20 para 20%.")
        if tipo == "fixo" or cv == 0:
            base[e.chave] = media
            if tipo != "fixo":
                avisos.append(f"{rot} está como variável aleatória com coeficiente de variação (CV) zero e foi tratada como valor fixo.")
        else:
            if e.chave == "d" and m.chave == "estaca":
                raise ValueError("O diâmetro da estaca deve ser valor fixo.")
            try:
                base[e.chave] = Variavel(tipo, media, cv, nome=e.chave)
            except ValueError as x:
                raise ValueError(f"{rot}: {x}") from None
    limites = {e.chave: (e.minimo, e.maximo) for e in ativas if e.minimo is not None or e.maximo is not None}

    cor = {}
    for a, b, r in p["correlacao"]:
        if a in chaves and b in chaves and a != b:
            r = _n(r or 0, f"Correlação entre {a} e {b}")
            if not -1 < r < 1:
                raise ValueError(f"Correlação entre {a} e {b}: use um valor entre -1 e 1, sem incluir os extremos.")
            if r:
                cor[a, b] = r
    cens, nomes = [], {"Caso base"}
    for c in p["cenarios"]:
        nome = str(c.get("nome") or "").strip() or f"Cenário {len(cens) + 1}"
        if nome in nomes:
            raise ValueError(f"Há dois cenários com o nome '{nome}'. Use nomes diferentes.")
        mu = []
        for k, acao, v in c.get("mudancas") or []:
            if k not in chaves:
                continue
            v = _n(v, f"Cenário '{nome}', {k}")
            e = next(x for x in ativas if x.chave == k)
            b = base[k]
            novo = {"fixar": v, "media": v, "vezes": v * (b.media if isinstance(b, Variavel) else b)}.get(acao)
            if novo is not None and (e.minimo is not None and novo < e.minimo or e.maximo is not None and novo > e.maximo):
                raise ValueError(f"Cenário '{nome}': {e.nome} ficaria em {num(novo)}, fora do intervalo aceito.")
            if acao == "cv" and v < 0:
                raise ValueError(f"Cenário '{nome}': o coeficiente de variação (CV) não pode ser negativo.")
            mu.append((k, acao, v))
        if not mu:
            avisos.append(f"O cenário '{nome}' não muda nenhuma entrada usada neste cálculo e foi omitido.")
            continue
        nomes.add(nome)
        cens.append(Cenario(nome, mu))
    if len(cens) > fig.MAX_CENARIOS:
        raise ValueError(f"Use no máximo {fig.MAX_CENARIOS} cenários além do caso base.")

    fs_min = {}
    for s, v, _ in m.saidas:
        fs_min[s] = _n(p["fs_min"].get(s, v), f"Fator de segurança (FS) mínimo, {s}")
        if fs_min[s] <= 0:
            raise ValueError(f"Fator de segurança (FS) mínimo, {s}: use um valor positivo.")
    p.update(beta_alvo=_n(p["beta_alvo"], "Índice de confiabilidade (β) alvo"), semente=_n(p["semente"], "Semente", True),
             n_inicial=_n(p["n_inicial"], "Simulações iniciais", True), n_max=_n(p["n_max"], "Máximo de simulações", True),
             cv_alvo=_n(p["cv_alvo"], "Coeficiente de variação (CV) alvo"))
    if p["semente"] < 0:
        raise ValueError("Semente: use um número inteiro positivo.")
    if p["n_max"] > 2_000_000:
        raise ValueError("Máximo de simulações: use até 2.000.000. Probabilidades menores já passam para a amostragem por importância.")
    if not .02 <= p["cv_alvo"] <= .5:
        raise ValueError("Coeficiente de variação (CV) alvo: use entre 0,02 e 0,50.")

    def funcao(**v):
        with np.errstate(all="ignore"):
            return m.calcular(v, op)
    motor = Motor(funcao, base, fs_min, cor, limites, p["semente"], p["n_inicial"], p["n_max"], p["cv_alvo"])
    res = motor.simular(cens)

    for r in res:
        for k, v in r.cortes.items():
            if v >= .001:
                avisos.append(f"Cenário '{r.nome}': {num(100 * v, 1)}% dos valores sorteados de {next(e.nome for e in ativas if e.chave == k)} saíram dos limites físicos e foram "
                              "levados ao limite. Prefira a distribuição lognormal ou reduza o coeficiente de variação (CV).")
        for s, x in r.saidas.items():
            avisos += [f"Cenário '{r.nome}', {s}: {a}" for a in x.avisos]
            if m.chave == PROPRIA and (x.amostra < 0).any():
                avisos.append(f"Cenário '{r.nome}': {num(100 * np.mean(x.amostra < 0), 2)}% das simulações deram fator de segurança (FS) negativo, contado como falha. Confira a fórmula e as distribuições.")
    if m.chave != PROPRIA and any(0 < x.pf < 1e-6 for x in (r.saidas[list(r.saidas)[-1]] for r in res)):
        extra = " Dê um coeficiente de variação (CV) ao viés do método (M)." if "M" in base and not isinstance(base["M"], Variavel) else ""
        avisos.append("Há probabilidade de falha (pf) menor que 1 em 1 milhão. Nessa faixa, o erro da própria fórmula e as falhas de execução pesam mais que a "
                      "variação do solo. Leia o valor só como comparação entre cenários." + extra)
    return Contexto(p, m, op, ativas, base, cor, cens, res, fs_min, motor, list(dict.fromkeys(avisos)))


# ------------------------------------------------------------------ textos e tabelas
def texto_pf(s) -> str:
    if s.pf == 0:
        return f"menor que {fpf(s.ic[1])}" if np.ptp(s.amostra) else "zero"
    return fpf(s.pf) if s.pf < 1 else "100%"


def texto_beta(s) -> str:
    return num(s.beta) if np.isfinite(s.beta) else f"maior que {num(-stats.norm.ppf(s.ic[1]))}" if s.beta > 0 and np.ptp(s.amostra) else "sem falha" if s.beta > 0 else "sempre falha"


def pct(p) -> str:
    return "–" if p is None else "menos de 0,01%" if 0 < p < 1e-4 else f"{num(100 * p, 2)}%" if p < .1 else f"{num(100 * p, 1)}%"


def descrever_mudancas(c: Contexto, cen: Cenario) -> str:
    out = []
    for k, acao, v in cen.mudancas:
        e, b = c.por_chave(k), c.base[k]
        u = f" {e.unidade}" if e.unidade else ""
        casas = lambda x: num(x, 3 if abs(x) < 1 and round(x, 2) != x else 2)
        aleat = isinstance(b, Variavel)
        out.append({"fixar": f"{e.simbolo} fixo em {casas(v)}{u}", "media": f"{'média de ' if aleat else ''}{e.simbolo} igual a {casas(v)}{u}",
                    "vezes": f"{'média de ' if aleat else ''}{e.simbolo} multiplicada por {casas(v)}", "cv": f"coeficiente de variação (CV) de {e.simbolo} igual a {casas(v)}"}[acao])
    return "; ".join(out)


def tabela_cenarios(c: Contexto, verif: str) -> list:
    """Linhas da comparação: cenário, FS com as médias, FS médio, q5%, q95%, P(FS < mín), pf, β, situação."""
    return [[n, num(s.fs_medios), num(s.media), num(s.q05), num(s.q95), pct(s.p_norma), texto_pf(s), texto_beta(s), "Atende" if s.beta >= c.beta_alvo else "Não atende"]
            for n, s in c.serie(verif)]


def investigar(c: Contexto, s) -> str:
    """Qual parâmetro merece mais investigação."""
    solo = {k: v for k, v in s.postos.items() if c.modelo.chave == PROPRIA or c.por_chave(k).grupo in ("solo", "método", "água")}
    if not solo:
        return ""
    k = max(solo, key=lambda i: abs(solo[i]))
    if abs(solo[k]) < .1:
        return "Nenhum parâmetro do solo tem influência relevante no fator de segurança (FS) com as dispersões informadas."
    e = c.por_chave(k)
    como = ("merece prova de carga para reduzir a incerteza" if e.grupo == "método" else "merece mais investigação" if c.modelo.chave == PROPRIA
            else "merece mais investigação de campo e de laboratório")
    return f"O parâmetro do {'modelo' if c.modelo.chave == PROPRIA else 'terreno ou do método'} que mais comanda o fator de segurança (FS) é {c.rotulo(k)}, com correlação de postos de {num(solo[k])}. Ele {como}."


def conclusao(c: Contexto, verif: str) -> list:
    s = c.serie(verif)
    b = s[0][1]
    ruins = [n for n, x in s if x.beta < c.beta_alvo]
    out = [f"No caso base, o fator de segurança (FS) com os valores médios é {num(b.fs_medios)}, o índice de confiabilidade (β) é {texto_beta(b)} e a probabilidade de falha (pf) é {texto_pf(b)}. "
           f"O alvo de {num(c.beta_alvo)} para o índice de confiabilidade (β) {'é atendido' if b.beta >= c.beta_alvo else 'não é atendido'}."]
    if len(s) > 1:
        pior = max(s[1:], key=lambda t: t[1].pf)
        out.append(f"O cenário mais crítico é '{pior[0]}', com probabilidade de falha (pf) de {texto_pf(pior[1])}." if pior[1].pf > b.pf else "Nenhum cenário é pior que o caso base.")
        out.append("Todos os casos atendem ao alvo de confiabilidade." if not ruins else f"Não atendem ao alvo de confiabilidade: {', '.join(ruins)}.")
    olhar = c.fs_min if verif == CONJUNTO else {verif: c.fs_min[verif]}
    abaixo = [r.nome for r in c.resultados if any(r.saidas[v].fs_medios < f for v, f in olhar.items())]
    out.append("O fator de segurança (FS) com os valores médios fica abaixo do mínimo exigido em: " + ", ".join(abaixo) + "." if abaixo else
               "O fator de segurança (FS) com os valores médios atende ao mínimo exigido em todos os casos.")
    out.append(investigar(c, b))
    return [x for x in out if x]


def para_tela(c: Contexto) -> dict:
    """Resumo que não depende da vista escolhida."""
    return {"verificacoes": c.verificacoes, "principal": c.principal, "cenarios": [r.nome for r in c.resultados], "avisos": c.avisos, "modelo": c.modelo.nome,
            "mudancas": [[x.nome, descrever_mudancas(c, x)] for x in c.cenarios]}


def vista(c: Contexto, verif: str, cen: int) -> dict:
    """Resultados de uma verificação e de um cenário, com as figuras em SVG."""
    if verif not in c.verificacoes or not 0 <= cen < len(c.resultados):
        verif, cen = c.principal, 0
    r = c.resultados[cen]
    s = r.saidas[verif]

    def svg(k):
        t = c.figura(k, verif, cen, "svg").decode("utf-8")
        return t[t.index("<svg"):]
    figs = {k: svg(k) for k in ("betas", "histograma", "acumulada", "tornado", "postos")}
    figs["acumuladas"] = svg("acumuladas")
    if s.falhas:
        figs["convergencia"] = svg("convergencia")
    ic = " a ".join(f"{100 * v:.2g}%".replace(".", ",") for v in s.ic)
    m = {s_: v for s_, v in c.fs_min.items()}
    return {
        "verif": verif, "cenario": cen, "conclusao": conclusao(c, verif), "figuras": figs, "comparacao": tabela_cenarios(c, verif),
        "min": "o mínimo de cada verificação" if verif == CONJUNTO else num(m[verif]), "atende": s.beta >= c.beta_alvo,
        "norma_ok": all(r.saidas[v].fs_medios >= f for v, f in (c.fs_min.items() if verif == CONJUNTO else [(verif, c.fs_min[verif])])),
        "numeros": [[num(s.fs_medios), "Fator de segurança (FS) com todas as entradas na média"], [texto_beta(s), "Índice de confiabilidade (β): distância até a falha, em desvios padrão"],
                    [texto_pf(s).split(" (")[0], "Probabilidade de falha (pf): chance de FS menor que 1"], [pct(s.p_norma), "Chance de FS menor que o mínimo"]],
        "estatisticas": [["Média do fator de segurança (FS)", num(s.media, 3)], ["Desvio padrão", num(s.desvio, 3)], ["Coeficiente de variação (CV)", num(s.desvio / s.media, 3) if s.media else "–"],
                         ["Quantil de 5%", num(s.q05, 3)], ["Quantil de 95%", num(s.q95, 3)], ["Probabilidade de falha (pf)", texto_pf(s)],
                         ["Intervalo de confiança de 95% da pf", ic], ["Como a pf foi calculada", f"{s.metodo}, {num(s.n, 0)} simulações"],
                         ["Coeficiente de variação (CV) da estimativa da pf", num(s.cv_pf, 3) if np.isfinite(s.cv_pf) else "sem falhas"],
                         ["Simulações da distribuição do FS", num(len(s.amostra), 0)]],
        "sensibilidade": [[c.rotulo(k), num(a), num(b), num(abs(b - a)), num(s.postos[k])] for k, a, b in s.tornado], "investigar": investigar(c, s),
        "todas": [[v, num(x.fs_medios), num(x.media), texto_pf(x), texto_beta(x), pct(x.p_norma)] for v, x in r.saidas.items()],
    }


# ------------------------------------------------------------------ dados medidos, importação e exportação
def ajustar_dados(d) -> dict:
    """Média, CV e distribuição a partir de valores medidos colados pelo usuário."""
    txt = str(d.get("valores", ""))
    itens = [t for t in txt.replace("\n", " ").replace("\t", " ").replace(";", " ").split() if t]
    v = np.array([_n(t, "Valores medidos") for t in itens])
    if len(v) < 3:
        raise ValueError("Cole pelo menos 3 valores, separados por espaço, linha ou ponto e vírgula.")
    m, s = float(v.mean()), float(v.std(ddof=1))
    if s == 0 or m <= 0:
        raise ValueError("Os valores precisam ter média positiva e alguma variação.")
    tipo, obs = "lognormal" if (v > 0).all() else "normal", "Com menos de 8 valores não dá para escolher a distribuição pelos dados."
    if len(v) >= 8 and (v > 0).all():
        r = ajustar(v, tipos=["normal", "lognormal"], bootstrap=200, semente=1)
        r = {x.tipo: x for x in (r.values() if isinstance(r, dict) else r)}
        # a lognormal não dá valores negativos: só cede lugar à normal se os dados a rejeitarem
        tipo = "normal" if r["lognormal"].ad_p < .05 <= r["normal"].ad_p else "lognormal"
        obs = f"Os dados {'são compatíveis com a' if r[tipo].ad_p >= .05 else 'não aderem bem nem à'} distribuição {tipo} (valor-p de Anderson-Darling de {num(r[tipo].ad_p, 2)})."
    if len(v) < 20:
        obs += f" Com {len(v)} valores, a média e o coeficiente de variação (CV) ainda são incertos."
    return {"tipo": tipo, "media": round(m, 4), "cv": round(s / m, 4), "n": len(v), "obs": obs}


def importar_variaveis(d) -> dict:
    """Lê CSV com variavel; media; cv; distribuicao, o formato combinado para a Fase 2."""
    from geotecnia.estaqueamento import ler_csv
    df = ler_csv(d["conteudo"].encode("utf-8"))
    df.columns = [str(x).strip().lower() for x in df.columns]
    if not {"variavel", "media", "cv"} <= set(df.columns):
        raise ValueError("O arquivo precisa das colunas variavel, media e cv. A coluna distribuicao é opcional.")
    out = {}
    for i, l in enumerate(df.to_dict("records"), 2):
        cv = _n(l["cv"], f"Linha {i}, cv")
        t = str(l.get("distribuicao") or "").strip().lower()
        t = t if t in TIPOS else "lognormal"
        out[str(l["variavel"]).strip()] = {"tipo": t if cv > 0 else "fixo", "media": _n(l["media"], f"Linha {i}, media"), "cv": cv}
    return {"entradas": out}


def amostras_csv(c: Contexto, i: int) -> bytes:
    """Amostras de um cenário em CSV: ponto e vírgula, vírgula decimal, até 100 mil linhas."""
    r = c.resultados[i]
    n = min(r.n, CSV_MAX)
    cab = ["simulacao", *r.X, *[f"FS {s}" for s in r.saidas]]
    dados = np.column_stack([*[x[:n] for x in r.X.values()], *[s.amostra[:n] for s in r.saidas.values()]])
    b = io.StringIO()
    csv.writer(b, delimiter=";", lineterminator="\r\n").writerow(cab)
    np.savetxt(t := io.StringIO(), np.column_stack([np.arange(1, n + 1), dados]), fmt=["%d"] + ["%.6g"] * dados.shape[1], delimiter=";", newline="\r\n")
    return ("\ufeff" + b.getvalue() + t.getvalue().replace(".", ",")).encode("utf-8")


def resumo_csv(c: Contexto) -> bytes:
    """Resumo de todos os cenários e verificações em CSV."""
    b = io.StringIO()
    w = csv.writer(b, delimiter=";", lineterminator="\r\n")
    w.writerow(["cenario", "verificacao", "fs_com_medias", "fs_medio", "desvio_padrao", "quantil_5", "quantil_95", "fs_minimo", "prob_fs_menor_que_minimo", "pf", "beta", "cv_da_pf", "metodo", "simulacoes"])
    v = lambda x: "" if x is None or not np.isfinite(x) else f"{x:.6g}".replace(".", ",")
    for r in c.resultados:
        for n, s in r.saidas.items():
            w.writerow([r.nome, n, *map(v, (s.fs_medios, s.media, s.desvio, s.q05, s.q95, s.fs_min, s.p_norma, s.pf, s.beta, s.cv_pf)), s.metodo, s.n])
    return ("\ufeff" + b.getvalue()).encode("utf-8")


def configuracao(c: Contexto) -> bytes:
    """Configuração em JSON: abrir no app repete a análise com os mesmos sorteios."""
    return json.dumps(c.p, ensure_ascii=False, indent=1).encode("utf-8")


def vies_da_estaca(d) -> dict:
    m, v, f = vies_sugerido(d["tipo"], d["metodo"])
    return {"media": m, "cv": v, "fonte": f}
