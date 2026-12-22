"""Da entrada da tela (JSON) aos resultados; usado pela tela e pela memória de cálculo."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from geotecnia import estaqueamento as eq
from geotecnia.capacidade_estacas import CRAVADAS, METODOS, SOLOS, TIPOS_ESTACA, Estaca
from geotecnia.cravacao import FS_RECOMENDADO
from nucleo import beta_fs, decompor_fs, fs_para_beta, pf_fs

from . import figuras as fig
from . import siglas
from ..comum.formato import fpf, num

RAIZ = Path(__file__).resolve().parents[2]
EXEMPLO = RAIZ / "dados" / "exemplo_aoki"
DISTS = ("lognormal", "normal")
PROJETO, OBRA = "sondagens", "cravacao"
PF_PROPRIA = "Probabilidade de falha (pf) própria"
PUBLICADOS = [{"nome": "Barros et al. (2010), solução 1", "fs": 2.08, "vR": .117, "vS": .081},
              {"nome": "Barros et al. (2010), solução 2", "fs": 2.00, "vR": .197, "vS": .081},
              {"nome": "Batista, Rubatino e Duarte (2022)", "fs": 3.37, "vR": .215, "vS": .117}]
PADRAO = {
    "obra": "", "empresa": "", "autor": "", "local": "", "ficticio": False,
    "fonte": PROJETO, "tipo": "hélice contínua", "secao": "circular", "dimensao": .40, "area_ponta": 0, "perimetro": 0,
    "metodo": "Aoki-Velloso", "comprimento": 16, "cota_arrasamento": 0, "tres_valores": True, "limitar_ponta": True,
    "formula": "Brix", "equivalente": True,
    "vies_auto": True, "creditar_vies": False, "vies_media": 1.0, "vies_cv": .30, "cv_qd": .07, "cv_ql": .29,
    "alvo": "Whitman (1984), pf de 0,1%", "alvo_n": 1000, "alvo_periodo": "vida útil", "distribuicao": "automática",
    "tabelas": {}, "inverso": {},
}


def exemplo() -> dict:
    """Projeto de demonstração, com dados inventados."""
    t = {n: eq.ler_csv((EXEMPLO / f"{n}.csv").read_bytes()).to_dict("split") for n in eq.COLUNAS}
    return {**PADRAO, "obra": "Estaqueamento de demonstração", "ficticio": True, "cota_arrasamento": 99,
            "tabelas": {n: [v["columns"], *v["data"]] for n, v in t.items()}}


def esquema() -> dict:
    """Opções da tela."""
    return {"tipos": TIPOS_ESTACA, "cravadas": sorted(CRAVADAS), "metodos": METODOS, "solos": SOLOS, "formulas": list(FS_RECOMENDADO),
            "alvos": [*eq.BETA_ALVO, PF_PROPRIA], "colunas": eq.COLUNAS, "publicados": PUBLICADOS, "padrao": PADRAO,
            "siglas": siglas.SIGLAS, "simbolos": siglas.SIMBOLOS}


@dataclass
class Contexto:
    """Tudo o que a tela e a memória precisam."""
    p: dict
    res: eq.Resultado
    furos: list
    tabelas: dict
    nbr: dict
    mc: dict
    varredura: pd.DataFrame | None
    ajuste: dict | None
    dist: str
    alvo: tuple            # nome, β, período
    vies_fonte: str
    avisos: list
    conclusao: list

    @property
    def cravacao(self):
        return self.p["fonte"] == OBRA

    @property
    def pf_alvo(self):
        return float(stats.norm.sf(self.alvo[1]))

    @property
    def decomposicao(self):
        return decompor_fs(self.res.fs_previsto, self.res.v_solo, self.res.v_S)

    def figuras(self, formato="png"):
        """Lista de (chave, legenda, imagem)."""
        L = float(self.res.estacas.comprimento.median()) if "comprimento" in self.res.estacas else 0
        itens = [("densidades", f"Resistência e solicitação por estaca, distribuição {self.dist}", fig.densidades, self.res, self.dist),
                 ("planta", f"Planta com a probabilidade de falha (pf) de cada estaca, distribuição {self.dist}", fig.planta, self.res, self.furos, self.dist, self.pf_alvo),
                 ("curvas", f"Probabilidade de falha (pf) em função do fator de segurança (FS), distribuição {self.dist}", fig.curvas_pf, self.res, self.dist, self.pf_alvo)]
        if self.varredura is not None and len(self.varredura):
            itens.append(("comprimento", "Probabilidade de falha (pf) em função do comprimento da estaca", fig.pf_comprimento, self.varredura, self.pf_alvo, L))
        if self.ajuste:
            itens.append(("aderencia", "Aderência das distribuições aos valores de resistência", fig.aderencia, self.ajuste, self.res.amostra_unica))
        return [(k, leg, fig.salvar(f, *a, formato=formato)) for k, leg, f, *a in itens]


def _num(p, k, nome):
    try:
        v = eq._numero(p[k])
        if not np.isfinite(v):
            raise ValueError
        return v
    except (ValueError, TypeError):
        raise ValueError(f"{nome}: valor inválido ({p[k]}).") from None


def analisar(entrada: dict) -> Contexto:
    """Valida a entrada e calcula. Erros de dados saem como ValueError com mensagem em português."""
    p = {**PADRAO, **{k: v for k, v in entrada.items() if k in PADRAO}}
    n = lambda k, nome: _num(p, k, nome)
    obra = p["fonte"] == OBRA
    T = {}
    for t in ("estacas", "cargas", "cravacao" if obra else "sondagens"):
        cab, *linhas = p["tabelas"].get(t) or [[]]
        linhas = [l for l in linhas if any(str(c if c is not None else "").strip() for c in l)]
        if not linhas:
            raise ValueError(f"Tabela de {t}: sem linhas.")
        T[t] = eq.validar(pd.DataFrame(linhas, columns=cab), t)
        if "comprimento" in cab and t == "estacas" and T[t].comprimento.min() <= 0:
            raise ValueError("Tabela de estacas: comprimento deve ser positivo.")

    if p["vies_auto"]:
        m, v, fonte = (1.0, .30, eq.VIES_PADRAO[2]) if obra else eq.vies_sugerido(p["tipo"], p["metodo"], bool(p["creditar_vies"]))
    else:
        m, v, fonte = n("vies_media", "Média do viés"), n("vies_cv", "Coeficiente de variação (CV) do viés"), "Informado pelo usuário"
    p.update(vies_media=m, vies_cv=v)
    estaca = Estaca(p["tipo"], n("dimensao", "Diâmetro ou lado"), p["secao"] if p["tipo"] == "pré-moldada" else "circular",
                    n("area_ponta", "Área da ponta") or None, n("perimetro", "Perímetro") or None)
    op = eq.Opcoes(estaca, p["metodo"], n("comprimento", "Comprimento"), n("cota_arrasamento", "Cota de arrasamento"),
                   bool(p["tres_valores"]), m, v, n("cv_qd", "CV da carga permanente"), n("cv_ql", "CV da carga variável"),
                   bool(p["limitar_ponta"]))
    if obra:
        furos, varredura = [], None
        res = eq.analisar_cravacao(T["estacas"], T["cargas"], T["cravacao"], op, p["formula"], bool(p["equivalente"]))
    else:
        furos = eq.montar_sondagens(T["sondagens"])
        res = eq.analisar_projeto(furos, T["estacas"], T["cargas"], op)
        varredura = eq.varrer_comprimentos(furos, T["estacas"], T["cargas"], op,
                                           np.arange(3, max(f.prof[-1] for f in furos) + 5, 1.0))
    ajuste, nbr, mc = eq.ajuste_resistencia(res), eq.verificar_nbr6122(res), eq.monte_carlo_estaqueamento(res)
    contradiz = bool(ajuste and ajuste["lognormal"].ad_p < .05 <= ajuste["normal"].ad_p)
    dist = p["distribuicao"] if p["distribuicao"] in DISTS else "normal" if contradiz else "lognormal"
    if p["alvo"] in eq.BETA_ALVO:
        alvo = (p["alvo"], *eq.BETA_ALVO[p["alvo"]])
    else:
        k = n("alvo_n", "Uma falha a cada quantas estacas")
        if not 2 < k <= 1e12:
            raise ValueError("Uma falha a cada quantas estacas: use um número maior que 2.")
        alvo = (f"uma falha a cada {num(k, 0)} estacas", float(-stats.norm.ppf(1 / k)), str(p["alvo_periodo"]))

    avisos = list(res.avisos)
    if res.v_solo < .15 and not obra:
        avisos.append(f"O coeficiente de variação (CV) da resistência vindo do solo é {num(res.v_solo, 3)}, baixo. Confira se as "
                      f"{len(furos)} sondagens representam o terreno todo, porque a probabilidade de falha (pf) pode estar otimista.")
    if v == 0:
        avisos.append("Sem a incerteza do método, a previsão é tratada como verdadeira e a probabilidade de falha (pf) fica otimista.")
    if obra and not p["equivalente"]:
        avisos.append("A carga dinâmica de ruptura foi usada sem conversão. O fator de segurança (FS) não é comparável com 2,0.")
    if contradiz:
        avisos.append("Os dados contradizem a distribuição lognormal (teste de Anderson-Darling, 5%); a normal é a mais coerente com eles.")

    if mc["falhas"] >= 30 and mc["pf"] > 1.5 * res.pf(dist):
        avisos.append(f"A simulação de Monte Carlo dá probabilidade de falha (pf) de {fpf(mc['pf'])}, maior que a da fórmula do conjunto, {fpf(res.pf(dist))}. "
                      "As estacas ou cargas são muito diferentes entre si, e uma só curva não as representa. Use a simulação e o resultado de cada estaca.")
    d, beta, pf = res.estacas, res.beta(dist), res.pf(dist)
    ruins, pfa, sp = int((d[f"pf_{dist}"] > stats.norm.sf(alvo[1])).sum()), float(stats.norm.sf(alvo[1])), nbr["sem_prova"]
    pede = fs_para_beta(alvo[1], res.v_R, res.v_S, dist)
    conclusao = [
        f"O fator de segurança (FS) médio previsto é {num(res.fs_previsto)}. Com a distribuição {dist}, o índice de confiabilidade (β) é "
        f"{num(beta)} e a probabilidade de falha (pf) é {fpf(pf)}.",
        f"O índice de confiabilidade (β) alvo é {num(alvo[1])}, equivalente a uma probabilidade de falha (pf) de {fpf(pfa)}. "
        f"O estaqueamento {'atende' if beta >= alvo[1] else 'não atende'} a esse alvo.",
        f"{ruins} de {len(d)} estacas ficam acima da probabilidade de falha (pf) alvo. A mais crítica é a {d.estaca[d[f'pf_{dist}'].idxmax()]}.",
        "Pela NBR 6122, sem prova de carga, " + ("todas as estacas atendem" if sp["atende"] else f"{sp['nao_atendem']} de {len(d)} estacas não atendem")
        + " ao fator de segurança (FS) global de 2,0.",
        f"Mantidas as dispersões atuais, o alvo pede fator de segurança (FS) médio de {num(pede)}, já com o viés do método." if np.isfinite(pede)
        else "Mantidas as dispersões atuais, nenhum fator de segurança (FS) atinge o alvo com a distribuição normal."]
    return Contexto(p, res, furos, T, nbr, mc, varredura, ajuste, dist, alvo, fonte, avisos, conclusao)


def formulas(itens) -> list:
    """β e pf direto de FS, vR e vS: calculadora e comparação de soluções."""
    saida = []
    for i in itens:
        f, r, s = (_num(i, k, nome) for k, nome in (("fs", "Fator de segurança (FS)"), ("vR", "CV da resistência"), ("vS", "CV da solicitação")))
        if f <= 0 or min(r, s) < 0 or r + s == 0:
            raise ValueError("Use fator de segurança (FS) positivo e pelo menos um coeficiente de variação (CV) maior que zero.")
        saida.append({"nome": str(i.get("nome", "")), "fs": f, "vR": r, "vS": s,
                      **{f"beta_{d}": num(float(beta_fs(f, r, s, d))) for d in DISTS}, **{f"pf_{d}": fpf(float(pf_fs(f, r, s, d))) for d in DISTS}})
    return saida


def linhas_norma(c: Contexto) -> list:
    """Quadro NBR 6122 × confiabilidade: critério, exigido, obtido, situação."""
    q = c.nbr
    diz = lambda s: "Atende" if s["atende"] else f"Não atende ({s['nao_atendem']} de {len(c.res.estacas)} estacas)"
    obtido = f"{num(q['fs_min'])} na estaca {q['estaca_critica']}"
    out = [["Fator de segurança (FS) global, sem prova de carga", "2,0 em cada estaca", obtido, diz(q["sem_prova"])],
           ["Fator de segurança (FS) global, com provas de carga na fase de projeto", "1,6 em cada estaca", obtido, diz(q["com_prova"])]]
    if "caracteristica" in q:
        k = q["caracteristica"]
        out.append([f"Carga admissível pela resistência característica (Rk), {k['n']} furos", f"S até {num(k['Padm'], 0)} kN",
                    f"S máxima de {num(k['S_max'], 0)} kN", diz(k)])
    for d in DISTS:
        b = c.res.beta(d)
        out.append([f"Índice de confiabilidade (β), distribuição {d}", f"{num(c.alvo[1])} ou mais", num(b), "Atende" if b >= c.alvo[1] else "Não atende"])
    return out


def para_tela(c: Contexto) -> dict:
    """Resultado em JSON para a interface."""
    r, d, dist = c.res, c.res.estacas, c.dist
    ic = " a ".join(f"{100 * v:.3g}%".replace(".", ",") for v in c.mc["ic"])
    est = d.sort_values(f"pf_{dist}", ascending=False)
    return {
        "dist": dist, "conclusao": c.conclusao, "avisos": c.avisos, "atende": r.beta(dist) >= c.alvo[1],
        "vies": {"media": num(c.p["vies_media"]), "cv": num(c.p["vies_cv"]), "fonte": c.vies_fonte},
        "solucao": {"fs": round(r.fs, 4), "vR": round(r.v_R, 4), "vS": round(r.v_S, 4)},
        "resumo": [["Fator de segurança (FS) médio previsto", num(r.fs_previsto), num(r.fs_previsto)],
                   ["Fator de segurança (FS) médio com o viés do método", num(r.fs), num(r.fs)],
                   ["Índice de confiabilidade (β)", num(r.beta()), num(r.beta("normal"))],
                   ["Probabilidade de falha (pf) global", fpf(r.pf()), fpf(r.pf("normal"))],
                   ["Média da probabilidade de falha (pf) das estacas", fpf(d.pf_lognormal.mean()), fpf(d.pf_normal.mean())]],
        "grandezas": [["Resistência média, com o viés do método (kN)", num(r.mu_R, 0)], ["Solicitação média (kN)", num(r.mu_S, 0)],
                      ["Coeficiente de variação (CV) da resistência, só do solo", num(r.v_solo, 3)],
                      ["Coeficiente de variação (CV) da resistência, com o viés do método", num(r.v_R, 3)],
                      ["Coeficiente de variação (CV) da solicitação", num(r.v_S, 3)],
                      ["Probabilidade de falha (pf) por simulação de Monte Carlo", (fpf(c.mc["pf"]) if c.mc["falhas"] else "nenhuma falha") + f"; intervalo de 95%: {ic}"]],
        "norma": linhas_norma(c),
        "estacas": [[e.estaca, e.pilar, getattr(e, "furo", "nega"), num(e.S, 0), num(e.R_previsto, 0), num(e.FS_previsto),
                     num(e.beta_lognormal), fpf(e.pf_lognormal), num(e.beta_normal), fpf(e.pf_normal)] for e in est.itertuples()],
        "figuras": [{"chave": k, "legenda": leg, "svg": s.decode("utf-8")[s.decode("utf-8").index("<svg"):]} for k, leg, s in c.figuras("svg")],
    }
