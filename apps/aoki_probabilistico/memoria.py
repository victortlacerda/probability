"""Memória de cálculo passo a passo, no padrão ABNT.

A estaca mais crítica é calculada por extenso (carga, sondagem, resistência metro a metro, dispersões, β e pf); as
demais seguem o mesmo roteiro e saem no apêndice.
"""
from __future__ import annotations

from datetime import date

import numpy as np

from geotecnia.estaqueamento import FS_XI
from nucleo import fs_para_beta
from relatorio import Documento

from . import siglas
from .analise import Contexto, linhas_norma
from ..comum.formato import fpf, num

MESES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
ABNT = "ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS."
REFS = {
    "geo135": "GEOTECNIA. Lisboa: Sociedade Portuguesa de Geotecnia, n. 135, nov. 2015. p. 89-113.",
    "nbr": f"{ABNT} **NBR 6122**: projeto e execução de fundações. Rio de Janeiro: ABNT, 2022.",
    "aoki75": "AOKI, N.; VELLOSO, D. A. An approximate method to estimate the bearing capacity of piles. In: CONGRESSO PANAMERICANO DE MECÂNICA DOS SOLOS E ENGENHARIA DE FUNDAÇÕES, 5., 1975, Buenos Aires. **Anais** [...]. Buenos Aires: [s. n.], 1975.",
    "aoki02": "AOKI, N. Probabilidade de falha e carga admissível de fundação por estacas. **Revista Militar de Ciência e Tecnologia**, v. 19, n. 3, p. 48-64, 2002.",
    "barros": "BARROS, R. et al. Determinação do índice de confiabilidade e da probabilidade de ruína de fundações em estacas: estudo de caso. In: JORNADAS SUL-AMERICANAS DE ENGENHARIA ESTRUTURAL, 34., 2010, San Juan. **Anais** [...]. San Juan: [s. n.], 2010.",
    "batista": "BATISTA, S. H.; RUBATINO, F. S.; DUARTE, L. N. Probabilidade de ruína: aplicação dos métodos de Aoki e Monte Carlo. In: CONGRESSO BRASILEIRO DE MECÂNICA DOS SOLOS E ENGENHARIA GEOTÉCNICA, 20., 2022, Campinas. **Anais** [...]. [S. l.: s. n.], 2022. DOI: https://doi.org/10.4322/cobramseg.2022.0328.",
    "dantas": "DANTAS, P. D. U. **Análise de provas de carga estática em estacas do tipo hélice contínua executadas na Região Metropolitana do Recife**. 2018. Dissertação (Mestrado em Engenharia Civil) – Universidade Federal de Pernambuco, Recife, 2018.",
    "decourt": "DÉCOURT, L.; QUARESMA, A. R. Capacidade de carga de estacas a partir de valores de SPT. In: CONGRESSO BRASILEIRO DE MECÂNICA DOS SOLOS E ENGENHARIA DE FUNDAÇÕES, 6., 1978, Rio de Janeiro. **Anais** [...]. Rio de Janeiro: [s. n.], 1978.",
    "en": "EUROPEAN COMMITTEE FOR STANDARDIZATION. **EN 1990**: Eurocode: basis of structural design. Brussels: CEN, 2002.",
    "teixeira": "TEIXEIRA, A. H. Projeto e execução de fundações. In: SEMINÁRIO DE ENGENHARIA DE FUNDAÇÕES ESPECIAIS E GEOTECNIA, 3., 1996, São Paulo. **Anais** [...]. São Paulo: [s. n.], 1996.",
    "ufpr": "UNIVERSIDADE FEDERAL DO PARANÁ. Grupo de Estudos em Geotecnia. **Fórmulas dinâmicas**: aula 7. Curitiba: UFPR, 2019. Disponível em: https://gegeo.ufpr.br/wp-content/uploads/2024/09/aula7.pdf. Acesso em: 21 dez. 2026.",
    "whitman": "WHITMAN, R. V. Evaluating calculated risk in geotechnical engineering. **Journal of Geotechnical Engineering**, New York, v. 110, n. 2, p. 145-188, 1984.",
    "zhang": "ZHANG, J. **Probability analysis in civil engineering**. Shanghai: Tongji University, [20--]. Curso on-line, capítulos 1 a 12. Disponível em: https://www.icourse163.org/en/mooc/course/TONGJI1-1458231167. Acesso em: 21 dez. 2026.",
}
METODO_REF = {"Aoki-Velloso": "Aoki e Velloso (1975)", "Décourt-Quaresma": "Décourt e Quaresma (1978)", "Teixeira": "Teixeira (1996)"}


def t(v, casas=2):
    """Número para dentro da equação."""
    return num(v, casas).replace(",", "{,}")


def _resistencia(doc, c, e):
    """Passo 3 no projeto: resistência da estaca crítica pela sondagem."""
    from geotecnia.capacidade_estacas import CRAVADAS, capacidade
    op, est = c.res.opcoes, c.res.opcoes.estaca
    furo = next(f for f in c.furos if f.nome == e.furo)
    topo = furo.cota - op.cota_arrasamento
    calc = [capacidade(furo, est, op.metodo, topo, topo + e.comprimento, k, op.limitar_ponta) for k in ((-1, 0, 1) if op.tres_valores else (0,))]
    r = calc[len(calc) // 2]
    q, m = r.detalhe, op.metodo
    doc.h(2, "Passo 2: sondagem que representa a estaca")
    doc.p(f"Cada estaca usa a sondagem mais próxima em planta, o que divide o terreno em polígonos de Voronoi. A estaca {e.estaca} fica a "
          f"{num(e.distancia, 1)} m do furo {e.furo}. A boca do furo está na cota {num(furo.cota)} m e o topo da estaca (arrasamento), na cota "
          f"{num(op.cota_arrasamento)} m. A profundidade da ponta, medida na sondagem, é:")
    doc.eq(rf"z_{{ponta}} = (z_{{boca}} - z_{{arrasamento}}) + L = ({t(furo.cota)} - {t(op.cota_arrasamento)}) + {t(e.comprimento)} = {t(q['prof_ponta'])}\ \mathrm{{m}}")
    doc.h(2, "Passo 3: resistência prevista da estaca")
    doc.p(f"A resistência (R) é a soma da resistência lateral (RL), do atrito ao longo do fuste, com a resistência de ponta (RP). O método é o de "
          f"{METODO_REF[m]}, que parte do índice de resistência à penetração (N_SPT) da sondagem.")
    doc.h(3, "Geometria da estaca")
    if not est.area_ponta and not est.perimetro:
        d = t(est.dimensao)
        doc.eq(rf"A_P = \frac{{\pi D^2}}{{4}} = \frac{{\pi \times {d}^2}}{{4}} = {t(q['Ap'], 4)}\ \mathrm{{m^2}} \qquad U = \pi D = \pi \times {d} = {t(q['U'], 3)}\ \mathrm{{m}}"
               if est.secao == "circular" else
               rf"A_P = D^2 = {d}^2 = {t(q['Ap'], 4)}\ \mathrm{{m^2}} \qquad U = 4 D = 4 \times {d} = {t(q['U'], 3)}\ \mathrm{{m}}")
        doc.p("em que AP é a área da ponta, U é o perímetro do fuste e D é o diâmetro ou lado da estaca.")
    else:
        doc.p(f"A área da ponta (AP) é {num(q['Ap'], 4)} m² e o perímetro do fuste (U) é {num(q['U'], 3)} m, com os valores próprios informados pelo usuário.")
    doc.h(3, "Resistência lateral")
    tr, Rl = q["trechos"], t(r.lateral, 1)
    if m == "Aoki-Velloso":
        doc.p(f"Cada metro de solo contribui conforme o coeficiente K, a razão de atrito α e o N_SPT (limitado a 40). Para estaca do tipo {est.tipo}, o fator F2 é {num(q['F2'])}.")
        doc.eq(r"R_L = U \sum \frac{\alpha\, K\, N}{F_2}\, \Delta z")
        cab = ["Profundidade (m)", "Solo", "N_SPT", "K (kPa)", "α (%)", "Trecho Δz (m)", "Atrito (kPa)", "Parcela de RL (kN)"]
        lin = [[num(x["prof"], 1), x["solo"], num(x["N"], 0), num(x["K"], 0), num(100 * x["alfa"], 1), num(x["dz"]), num(x["rl"], 1), num(x["Rl"], 1)] for x in tr]
        larg = [2, 2.6, 1.3, 1.4, 1.2, 1.6, 1.5, 1.8]
    elif m == "Décourt-Quaresma":
        doc.p("O método usa a média do N_SPT ao longo do fuste (NL), limitado entre 3 e 50, sem as leituras já usadas na ponta. O coeficiente β, deste "
              "método, depende do tipo de estaca e do solo; não é o índice de confiabilidade.")
        doc.eq(rf"R_L = U \cdot 10 \left(\frac{{N_L}}{{3}} + 1\right) \sum \beta\, \Delta z \qquad N_L = {t(q['NL'])}")
        cab = ["Profundidade (m)", "Solo", "N_SPT", "Entra na média NL", "Coeficiente β", "Trecho Δz (m)", "Parcela de RL (kN)"]
        lin = [[num(x["prof"], 1), x["solo"], num(x["N"], 0), "sim" if x["na_media"] else "não", num(x["beta"]), num(x["dz"]), num(x["Rl"], 1)] for x in tr]
        larg = [2, 2.6, 1.3, 1.8, 1.8, 1.8, 1.9]
    else:
        doc.p("O método usa a média do N_SPT ao longo do fuste (NL), limitado a 40, e um coeficiente β que depende do tipo de estaca; não é o índice de confiabilidade.")
        doc.eq(rf"R_L = \beta\, N_L\, U\, L = {t(q['beta'], 0)} \times {t(q['NL'])} \times {t(q['U'], 3)} \times {t(q['L_solo'])} = {Rl}\ \mathrm{{kN}}")
        cab = ["Profundidade (m)", "Solo", "N_SPT", "Trecho Δz (m)", "Parcela de RL (kN)"]
        lin = [[num(x["prof"], 1), x["solo"], num(x["N"], 0), num(x["dz"]), num(x["Rl"], 1)] for x in tr]
        larg = [2, 2.6, 1.3, 1.8, 1.9]
    doc.tab(cab, lin + [["**Total**", *[""] * (len(cab) - 2), f"**{num(r.lateral, 1)}**"]], f"Resistência lateral (RL) da estaca {e.estaca}, metro a metro",
            "N_SPT é o índice de resistência à penetração, já com os limites do método. Δz é o comprimento de estaca que cada leitura representa.", larguras=larg)
    doc.eq(rf"R_L = {Rl}\ \mathrm{{kN}}")
    doc.h(3, "Resistência de ponta")
    A, Rp = t(q["Ap"], 4), t(r.ponta_calculada, 1)
    leit = ", ".join(num(x, 0) for x in q.get("leituras_ponta", []))
    if m == "Aoki-Velloso":
        doc.p(f"Na cota de apoio há {q['solo_ponta']}, com K de {num(q['K'], 0)} kPa e N_SPT de {num(q['Np'], 0)}. O fator F1 do tipo de estaca é {num(q['F1'])}.")
        doc.eq(rf"R_P = \frac{{K\, N_P}}{{F_1}}\, A_P = \frac{{{t(q['K'], 0)} \times {t(q['Np'], 0)}}}{{{t(q['F1'])}}} \times {A} = {Rp}\ \mathrm{{kN}}")
    elif m == "Décourt-Quaresma":
        doc.p(f"Na cota de apoio há {q['solo_ponta']}, com C de {num(q['C'], 0)} kPa e coeficiente α de {num(q['alfa'])}. NP é a média das leituras da ponta, da anterior e da posterior ({leit}).")
        doc.eq(rf"R_P = \alpha\, C\, N_P\, A_P = {t(q['alfa'])} \times {t(q['C'], 0)} \times {t(q['Np'])} \times {A} = {Rp}\ \mathrm{{kN}}")
    else:
        doc.p(f"Na cota de apoio há {q['solo_ponta']}, com coeficiente α de {num(q['alfa'], 0)} kPa. NP é a média das leituras de quatro diâmetros acima a um diâmetro abaixo da ponta ({leit}).")
        doc.eq(rf"R_P = \alpha\, N_P\, A_P = {t(q['alfa'], 0)} \times {t(q['Np'])} \times {A} = {Rp}\ \mathrm{{kN}}")
    if q["limitar_ponta"]:
        doc.p(("Por escolha do usuário, a resistência de ponta não passa do valor da resistência lateral. " if est.tipo in CRAVADAS else
               "Nas estacas não cravadas, a NBR 6122 (ABNT, 2022) limita a resistência de ponta prevista por método semiempírico ao valor da resistência lateral. ")
              + ("O limite governa: " if r.ponta < r.ponta_calculada else "O limite não altera o valor: ") + f"a resistência de ponta adotada é {num(r.ponta, 1)} kN.")
    doc.h(3, "Resistência total")
    doc.eq(rf"R = R_L + R_P = {Rl} + {t(r.ponta, 1)} = {t(r.total, 1)}\ \mathrm{{kN}}")
    if len(calc) == 3:
        doc.p("Para captar a variação do solo na cota de apoio, a resistência é calculada três vezes, com a ponta na cota de projeto, 1 m acima e 1 m abaixo, e o fuste inalterado (Barros et al., 2010).")
        doc.tab(["Posição da ponta", "RL (kN)", "RP (kN)", "R (kN)"],
                [[nome, num(x.lateral, 1), num(x.ponta, 1), num(x.total, 1)] for nome, x in zip(("1 m acima", "Cota de projeto", "1 m abaixo"), calc)],
                f"Três valores de resistência da estaca {e.estaca}", "RL é a resistência lateral, RP é a resistência de ponta e R é a resistência total.")
        doc.eq(r"\bar{R} = \frac{" + " + ".join(t(x.total, 1) for x in calc) + rf"}}{{3}} = {t(e.R_previsto, 1)}\ \mathrm{{kN}}")


def _resistencia_nega(doc, c, e):
    from geotecnia.cravacao import FS_RECOMENDADO, resistencia_nega
    l = c.tabelas["cravacao"].set_index("estaca").loc[e.estaca]
    f = c.p["formula"]
    dyn = resistencia_nega(f, *l, equivalente_estatica=False)
    doc.h(2, "Passo 2: dados de cravação")
    doc.p("A nega é o quanto a estaca ainda penetra ao fim da cravação, medida em dez golpes do martelo. Quanto menor a nega, maior a resistência.")
    doc.tab(["Grandeza", "Valor"], [["Peso do martelo (Wr)", f"{num(l.peso_martelo, 1)} kN"], ["Peso da estaca (Wp)", f"{num(l.peso_estaca, 1)} kN"],
                                    ["Altura de queda (h)", f"{num(l.altura_queda)} m"], ["Nega em dez golpes", f"{num(l.nega_10_golpes, 1)} mm"],
                                    ["Nega por golpe (s)", f"{num(l.nega_10_golpes / 1e4, 5)} m"]], f"Dados de cravação da estaca {e.estaca}")
    doc.h(2, "Passo 3: resistência pela nega")
    doc.p(f"A fórmula de {f} iguala a energia do martelo ao trabalho de cravar a estaca (Universidade Federal do Paraná, 2019).")
    W, P, h, s = t(l.peso_martelo, 1), t(l.peso_estaca, 1), t(l.altura_queda), t(l.nega_10_golpes / 1e4, 5)
    if f == "Brix":
        doc.eq(rf"R_{{din}} = \frac{{W_r^2\, W_p\, h}}{{s\,(W_r + W_p)^2}} = \frac{{{W}^2 \times {P} \times {h}}}{{{s} \times ({W} + {P})^2}} = {t(dyn, 1)}\ \mathrm{{kN}}")
    else:
        doc.eq(rf"R_{{din}} = \frac{{W_r^2\, h}}{{s\,(W_r + W_p)}} = \frac{{{W}^2 \times {h}}}{{{s} \times ({W} + {P})}} = {t(dyn, 1)}\ \mathrm{{kN}}")
    if c.p["equivalente"]:
        k = FS_RECOMENDADO[f]
        doc.p(f"Essa carga é dinâmica e supera muito a resistência estática. O fator de segurança (FS) recomendado para a fórmula é {num(k, 0)}. Para comparar com o fator "
              "de segurança (FS) global de 2,0, adota-se a resistência estática equivalente, critério deste programa:")
        doc.eq(rf"R = \frac{{2{{,}}0}}{{{t(k, 0)}}}\, R_{{din}} = \frac{{2{{,}}0}}{{{t(k, 0)}}} \times {t(dyn, 1)} = {t(e.R_previsto, 1)}\ \mathrm{{kN}}")
    else:
        doc.p("Por escolha do usuário, a carga dinâmica foi adotada como resistência (R), sem conversão.")


def _betas(doc, fs, vR, vS, bl, bn, pl, pn):
    F, r, s = t(fs, 3), t(vR, 3), t(vS, 3)
    doc.eq(rf"\beta_{{lognormal}} = \frac{{\ln\left(FS\,\sqrt{{(1+v_S^2)/(1+v_R^2)}}\right)}}{{\sqrt{{\ln[(1+v_R^2)(1+v_S^2)]}}}}"
           rf" = \frac{{\ln\left({F}\,\sqrt{{(1+{s}^2)/(1+{r}^2)}}\right)}}{{\sqrt{{\ln[(1+{r}^2)(1+{s}^2)]}}}} = {t(bl)}")
    doc.eq(rf"\beta_{{normal}} = \frac{{1 - 1/FS}}{{\sqrt{{v_R^2 + (v_S/FS)^2}}}} = \frac{{1 - 1/{F}}}{{\sqrt{{{r}^2 + ({s}/{F})^2}}}} = {t(bn)}")
    doc.p("A função Φ, distribuição acumulada da normal padrão, converte o índice de confiabilidade (β) em probabilidade de falha (pf):")
    doc.eq(r"p_f = \Phi(-\beta)")
    doc.p(f"Com a distribuição lognormal, a probabilidade de falha (pf) é {fpf(pl)}. Com a normal, é {fpf(pn)}.")


def montar(c: Contexto) -> Documento:
    """Monta a memória completa a partir da análise."""
    p, res, d, dist = c.p, c.res, c.res.estacas, c.dist
    op, hoje = res.opcoes, date.today()
    e = next(d.loc[[d[f"pf_{dist}"].idxmax()]].itertuples())
    doc = Documento(p["obra"] or "Estaqueamento", "Memória de cálculo do fator de segurança probabilístico de Aoki", {
        "empresa": p["empresa"], "autor": p["autor"], "local": p["local"], "ano": str(hoje.year),
        "natureza": "Relatório técnico com memória de cálculo da confiabilidade de fundação por estacas"
                    + (f", referente à obra {p['obra']}" if p["obra"] else "") + (". Dados fictícios, só para demonstração." if p["ficticio"] else ".")})
    doc.siglas, doc.simbolos = siglas.SIGLAS, siglas.SIMBOLOS
    usadas = {"nbr", "aoki02", "barros", "batista", "zhang"}
    usadas |= {"ufpr"} if c.cravacao else {{"Aoki-Velloso": "aoki75", "Décourt-Quaresma": "decourt", "Teixeira": "teixeira"}[p["metodo"]]}
    if "Whitman" in c.alvo[0]:
        usadas.add("whitman")
    if "EN 1990" in c.alvo[0]:
        usadas.add("en")
    if "Dantas" in c.vies_fonte:
        usadas.add("dantas")
    if "Geotecnia n.º 135" in c.vies_fonte:
        usadas.add("geo135")
    doc.refs = [REFS[k] for k in usadas]
    doc.resumo = (("Os dados deste relatório são fictícios e servem só para demonstração. " if p["ficticio"] else "")
                  + f"Este relatório calcula a confiabilidade de um estaqueamento com {len(d)} estacas pelo método probabilístico de Aoki, que trata a resistência "
                    "das estacas e as cargas como duas populações estatísticas. " + " ".join(c.conclusao))
    doc.palavras = ["fundações", "estacas", "confiabilidade", "fator de segurança", "probabilidade de falha"]
    como = "pelo diário de cravação" if c.cravacao else f"pelas sondagens, com o método de {METODO_REF[p['metodo']]}"

    doc.h(1, "Introdução")
    doc.p(f"O objetivo é avaliar a segurança das {len(d)} estacas de {d.pilar.nunique()} pilares, com a resistência estimada {como}. Além do fator de segurança (FS), "
          "o cálculo leva em conta a dispersão da resistência e das cargas.")
    if p["ficticio"]:
        doc.p("**Os dados são fictícios e servem só para demonstração. Não usar em projeto.**")
    doc.p("Dois projetos com o mesmo fator de segurança (FS) podem ter chances de falha muito diferentes, porque o fator de segurança (FS) compara só valores médios. "
          "Aoki (2002) propõe tratar a resistência e a solicitação como duas populações estatísticas e calcular a chance de a segunda superar a primeira.")
    doc.p(f"O relatório apresenta os conceitos, os dados, a memória de cálculo passo a passo, a verificação normativa e a conclusão. A memória calcula por extenso a estaca {e.estaca}, "
          "a de maior probabilidade de falha (pf). As demais seguem o mesmo roteiro, com resultados no Apêndice A.")

    doc.h(1, "Conceitos usados no cálculo")
    doc.p("**Resistência (R) e solicitação (S).** Resistência é a carga que rompe o solo em volta da estaca. Solicitação é a carga que chega à estaca. A falha ocorre quando S supera R.")
    doc.p("**Fator de segurança (FS).** É a resistência dividida pela solicitação. Um valor de 2,0 indica resistência igual ao dobro da carga.")
    doc.p("**Coeficiente de variação (CV).** É o desvio padrão dividido pela média. Mede o quanto os valores se espalham em torno da média. Nas equações aparece como v.")
    doc.p("**Índice de confiabilidade (β).** É a distância entre o projeto e a falha, contada em desvios padrão da margem de segurança. Quanto maior, mais seguro.")
    doc.p("**Probabilidade de falha (pf).** É a chance de a solicitação superar a resistência. Uma probabilidade de 0,1% equivale a uma falha em cada 1.000 estacas.")
    doc.p("**Distribuições normal e lognormal.** Descrevem como os valores se espalham. A normal é simétrica e admite valores negativos. A lognormal só admite valores positivos e tem "
          "cauda mais longa à direita. Para a resistência, a normal costuma dar probabilidade de falha (pf) maior. Por isso as duas são apresentadas, e a escolha fica visível.")
    doc.p("**Viés do método (M).** É a resistência medida em prova de carga dividida pela prevista. Corrige o erro da fórmula usada na previsão.")

    doc.h(1, "Dados de entrada")
    est = op.estaca
    lin = [["Fonte da resistência", "diário de cravação (obra executada)" if c.cravacao else "sondagens à percussão (projeto)"], ["Tipo de estaca", est.tipo]]
    if c.cravacao:
        lin.append(["Fórmula dinâmica", p["formula"] + (", com conversão para resistência estática equivalente" if p["equivalente"] else ", sem conversão")])
    else:
        a, b = d.comprimento.min(), d.comprimento.max()
        lin += [["Seção", f"{est.secao}, {num(est.dimensao)} m"], ["Método de previsão", METODO_REF[p["metodo"]]],
                ["Comprimento", f"{num(a, 1)} m" if a == b else f"{num(a, 1)} a {num(b, 1)} m"], ["Cota de arrasamento", f"{num(op.cota_arrasamento)} m"],
                ["Sondagens", ", ".join(f.nome for f in c.furos)], ["Valores de resistência por estaca", "3" if op.tres_valores else "1"]]
    lin += [["Viés do método (M), média", num(op.vies_media)], ["Viés do método (M), coeficiente de variação (CV)", num(op.vies_cv)], ["Fonte do viés", c.vies_fonte],
            ["Coeficiente de variação (CV) da carga permanente", num(op.cv_qd)], ["Coeficiente de variação (CV) da carga variável", num(op.cv_ql)],
            ["Índice de confiabilidade (β) alvo", f"{num(c.alvo[1])}, {c.alvo[0]}; período de referência: {c.alvo[2]}"]]
    doc.tab(["Item", "Valor adotado"], lin, "Dados gerais do cálculo", larguras=[6, 10])
    n_est = d.groupby("pilar", sort=False).estaca.count()
    doc.tab(["Pilar", "Carga permanente (kN)", "Carga variável (kN)", "Número de estacas"],
            [[q.pilar, num(q.carga_permanente, 0), num(q.carga_variavel, 0), n_est[q.pilar]] for q in c.tabelas["cargas"].itertuples()], "Cargas dos pilares", fonte="dados do usuário")
    fontes_alvo = "Whitman (1984)" if "whitman" in usadas else "EN 1990 (European Committee for Standardization, 2002)" if "en" in usadas else ""
    doc.p("Os coeficientes de variação (CV) das cargas usuais, 0,07 e 0,29, são os do curso de Zhang ([20--])." + (f" O alvo de confiabilidade segue {fontes_alvo}." if fontes_alvo else ""))

    doc.h(1, "Memória de cálculo")
    doc.p(f"Os passos 1 a 6 calculam a estaca {e.estaca}, do pilar {e.pilar}. Os passos 7 a 10 tratam do conjunto das estacas.")
    k = int(n_est[e.pilar])
    q = c.tabelas["cargas"].set_index("pilar").loc[e.pilar]
    doc.h(2, "Passo 1: carga na estaca")
    doc.p("A carga do pilar é dividida igualmente pelas estacas do bloco, com carga centrada e bloco rígido. G é a parcela permanente, Q é a variável e n é o número de estacas.")
    doc.eq(rf"G = \frac{{{t(q.carga_permanente, 0)}}}{{{k}}} = {t(e.G, 1)}\ \mathrm{{kN}} \qquad Q = \frac{{{t(q.carga_variavel, 0)}}}{{{k}}} = {t(e.Q, 1)}\ \mathrm{{kN}}")
    doc.eq(rf"S = G + Q = {t(e.G, 1)} + {t(e.Q, 1)} = {t(e.S, 1)}\ \mathrm{{kN}}")
    (_resistencia_nega if c.cravacao else _resistencia)(doc, c, e)
    doc.h(2, "Passo 4: fator de segurança da estaca")
    doc.p("O fator de segurança (FS) previsto usa a resistência como saiu do método. É o valor comparado com a norma.")
    doc.eq(rf"FS_{{previsto}} = \frac{{R}}{{S}} = \frac{{{t(e.R_previsto, 1)}}}{{{t(e.S, 1)}}} = {t(e.FS_previsto)}")
    doc.p(f"Para a confiabilidade, a resistência é multiplicada pela média do viés do método (M), de {num(op.vies_media)}. Fonte do viés: {c.vies_fonte}.")
    doc.eq(rf"FS = M \cdot FS_{{previsto}} = {t(op.vies_media)} \times {t(e.FS_previsto)} = {t(e.FS)}")
    doc.h(2, "Passo 5: dispersão da resistência e da solicitação")
    vals = res.valores[d.index.get_loc(e.Index)]
    vs = float(np.std(vals, ddof=1) / np.mean(vals)) if len(vals) > 1 else 0.0
    if len(vals) > 1:
        doc.p("O coeficiente de variação (CV) do solo sai dos três valores de resistência, com desvio padrão amostral s:")
        doc.eq(rf"v_{{solo}} = \frac{{s}}{{\bar{{R}}}} = \frac{{{t(np.std(vals, ddof=1), 1)}}}{{{t(np.mean(vals), 1)}}} = {t(vs, 3)}")
    else:
        doc.p("Com um só valor de resistência por estaca, a dispersão do solo na própria estaca é nula, e a incerteza vem do viés do método.")
    doc.p("As dispersões do solo e do viés do método se combinam como produto de duas variáveis independentes:")
    comb = lambda a, b, r: rf"v_R = \sqrt{{(1+v_{{solo}}^2)(1+v_M^2) - 1}} = \sqrt{{(1+{t(a, 3)}^2)(1+{t(b, 3)}^2) - 1}} = {t(r, 3)}"
    doc.eq(comb(vs, op.vies_cv, e.v_R))
    doc.p("Na solicitação, combinam-se as incertezas da carga permanente e da variável:")
    doc.eq(rf"v_S = \frac{{\sqrt{{(v_G G)^2 + (v_Q Q)^2}}}}{{S}} = \frac{{\sqrt{{({t(op.cv_qd)} \times {t(e.G, 1)})^2 + ({t(op.cv_ql)} \times {t(e.Q, 1)})^2}}}}{{{t(e.S, 1)}}} = {t(e.v_S, 3)}")
    doc.h(2, "Passo 6: índice de confiabilidade e probabilidade de falha da estaca")
    doc.p("O índice de confiabilidade (β) é calculado com as duas distribuições (Barros et al., 2010; Zhang, [20--]).")
    _betas(doc, e.FS, e.v_R, e.v_S, e.beta_lognormal, e.beta_normal, e.pf_lognormal, e.pf_normal)

    doc.h(2, "Passo 7: população das resistências e das solicitações")
    doc.p(f"Agora as {len(d)} estacas são tratadas em conjunto. " + (
        f"Cada uma entra com os seus {len(vals)} valores de resistência, num total de {len(res.amostra_R)}." if len(vals) > 1 else "Cada uma entra com um valor de resistência."))
    if not c.cravacao:
        gr = d.assign(v=res.valores, L=d.comprimento).drop_duplicates(["furo", "L"])
        cont = d.groupby(["furo", "comprimento"]).estaca.count()
        doc.tab(["Furo", "Comprimento (m)", "Número de estacas", "Valores de resistência (R), em kN", "Média (kN)"],
                [[x.furo, num(x.L, 1), cont[x.furo, x.L], "; ".join(num(v, 0) for v in x.v), num(np.mean(x.v), 0)] for x in gr.sort_values(["furo", "L"]).itertuples()],
                "Resistência prevista por furo de sondagem", larguras=[1.5, 2, 2, 5, 2])
    N, sR, mS = len(res.amostra_R), float(np.std(res.amostra_R, ddof=1)), res.mu_S
    mR = float(res.amostra_R.mean())
    doc.p("Média, desvio padrão e coeficiente de variação (CV) da resistência prevista:")
    doc.eq(rf"\bar{{R}} = \frac{{\sum R_i}}{{N}} = \frac{{{t(res.amostra_R.sum(), 0)}}}{{{N}}} = {t(mR, 1)}\ \mathrm{{kN}} \qquad s_R = \sqrt{{\frac{{\sum (R_i - \bar{{R}})^2}}{{N - 1}}}} = {t(sR, 1)}\ \mathrm{{kN}}")
    doc.eq(rf"v_{{solo}} = \frac{{s_R}}{{\bar{{R}}}} = \frac{{{t(sR, 1)}}}{{{t(mR, 1)}}} = {t(res.v_solo, 3)}")
    doc.p("Com o viés do método (M):")
    doc.eq(rf"\mu_R = M\,\bar{{R}} = {t(op.vies_media)} \times {t(mR, 1)} = {t(res.mu_R, 1)}\ \mathrm{{kN}}")
    doc.eq(comb(res.v_solo, op.vies_cv, res.v_R))
    sS = res.v_pop * mS
    doc.p("Na solicitação, a dispersão das cargas entre as estacas se soma à incerteza de cada carga:")
    doc.eq(rf"\mu_S = \frac{{\sum S_i}}{{n}} = \frac{{{t(d.S.sum(), 0)}}}{{{len(d)}}} = {t(mS, 1)}\ \mathrm{{kN}} \qquad v_{{pop}} = \frac{{s_S}}{{\mu_S}} = \frac{{{t(sS, 1)}}}{{{t(mS, 1)}}} = {t(res.v_pop, 3)}")
    var = float(((op.cv_qd * d.G) ** 2 + (op.cv_ql * d.Q) ** 2).mean())
    doc.eq(rf"v_S = \sqrt{{v_{{pop}}^2 + \frac{{\sum[(v_G G_i)^2 + (v_Q Q_i)^2]}}{{n\,\mu_S^2}}}} = \sqrt{{{t(res.v_pop, 3)}^2 + \frac{{{t(var, 1)}}}{{{t(mS, 1)}^2}}}} = {t(res.v_S, 3)}")

    doc.h(2, "Passo 8: índice de confiabilidade e probabilidade de falha do conjunto")
    doc.p("O resultado do conjunto é o de uma estaca sorteada ao acaso no estaqueamento.")
    doc.eq(rf"FS = \frac{{\mu_R}}{{\mu_S}} = \frac{{{t(res.mu_R, 1)}}}{{{t(mS, 1)}}} = {t(res.fs)}")
    _betas(doc, res.fs, res.v_R, res.v_S, res.beta(), res.beta("normal"), res.pf(), res.pf("normal"))
    figs = {a: (leg, png) for a, leg, png in c.figuras()}
    doc.img(figs["densidades"][1], figs["densidades"][0])
    doc.p("A falha vem da região em que as duas curvas se sobrepõem.")
    if c.ajuste:
        doc.p("Para verificar qual distribuição representa melhor a resistência, os valores sem repetição passam pelos testes de Kolmogorov-Smirnov e de Anderson-Darling, "
              "que comparam os dados com a curva teórica. Valor-p abaixo de 0,05 indica que os dados rejeitam a distribuição.")
        doc.tab(["Distribuição", "Valor-p, Kolmogorov-Smirnov", "Valor-p, Anderson-Darling"], [[a.capitalize(), num(x.ks_p, 3), num(x.ad_p, 3)] for a, x in c.ajuste.items()],
                "Testes de aderência", f"{len(res.amostra_unica)} valores, sem repetir estacas ligadas ao mesmo furo. Os testes são aproximados, porque os valores de um mesmo furo são correlacionados."
                if not c.cravacao else f"{len(res.amostra_unica)} valores.")
        doc.img(figs["aderencia"][1], figs["aderencia"][0])

    doc.h(2, "Passo 9: conferência por simulação de Monte Carlo")
    ic = " a ".join(f"{100 * v:.3g}%".replace(".", ",") for v in c.mc["ic"])
    doc.p(f"A simulação de Monte Carlo repete o problema {num(c.mc['n'], 0)} vezes com valores sorteados, como em Batista, Rubatino e Duarte (2022). Em cada vez, sorteia uma estaca, um dos seus valores de resistência, o viés do método e as "
          "cargas, e conta as vezes em que a solicitação supera a resistência. Não usa as curvas do passo 8, e por isso serve de conferência.")
    doc.eq(rf"p_f = \frac{{n_{{falhas}}}}{{n_{{total}}}} = \frac{{{t(c.mc['falhas'], 0)}}}{{{t(c.mc['n'], 0)}}}")
    doc.p((f"O resultado é {fpf(c.mc['pf'])}, " if c.mc["falhas"] else "Nenhuma falha foi simulada, ") + f"com intervalo de confiança de 95% entre {ic.replace(' a ', ' e ')}. "
          f"A média da probabilidade de falha (pf) das estacas, com a distribuição lognormal, é {fpf(d.pf_lognormal.mean())}, e a fórmula do passo 8 dá {fpf(res.pf())}.")

    doc.h(2, "Passo 10: decomposição do fator de segurança")
    dc = c.decomposicao
    doc.p("Barros et al. (2010) separam o fator de segurança (FS) em duas partes. A primeira, γS·γR, cobre a dispersão dos dados. A segunda, γf·γm, é a margem que sobra. "
          "Os valores característicos são os quantis de 5% da normal, a 1,645 desvio padrão da média.")
    doc.eq(rf"\gamma_S = 1 + 1{{,}}645\,v_S = 1 + 1{{,}}645 \times {t(res.v_S, 3)} = {t(dc.gama_S, 3)}")
    if np.isfinite(dc.gama_R):
        doc.eq(rf"\gamma_R = \frac{{1}}{{1 - 1{{,}}645\,v_{{solo}}}} = \frac{{1}}{{1 - 1{{,}}645 \times {t(res.v_solo, 3)}}} = {t(dc.gama_R, 3)}")
        doc.eq(rf"\gamma_f\,\gamma_m = \frac{{FS_{{previsto}}}}{{\gamma_S\,\gamma_R}} = \frac{{{t(dc.fs)}}}{{{t(dc.gama_S, 3)} \times {t(dc.gama_R, 3)}}} = {t(dc.gama_f_gama_m)}")
        doc.p(f"O valor {num(dc.gama_f_gama_m)} é também o fator de segurança característico, Rk/Sk.")
    else:
        doc.p("Com esta dispersão, o quantil de 5% da resistência não é positivo, e a decomposição não se aplica.")

    doc.h(1, "Verificação normativa")
    doc.p("A NBR 6122 (ABNT, 2022) pede fator de segurança (FS) global de 2,0 em cada estaca, reduzido para 1,6 quando há provas de carga na fase de projeto. A comparação usa a resistência prevista, sem o viés do método.")
    if "caracteristica" in c.nbr:
        x = c.nbr["caracteristica"]
        R = np.array(list(res.R_furos.values()))
        doc.p(f"A norma também permite partir da resistência característica (Rk), com fatores que dependem do número de sondagens. Com {x['n']} "
              f"{'furo' if x['n'] == 1 else 'furos'}, ξ1 é {num(x['xi1'])} e ξ2 é {num(x['xi2'])}. A resistência de cada furo é a da cota de projeto.")
        doc.eq(rf"R_k = \min\left(\frac{{R_{{med}}}}{{\xi_1}};\ \frac{{R_{{min}}}}{{\xi_2}}\right) = \min\left(\frac{{{t(R.mean(), 1)}}}{{{t(x['xi1'])}}};\ \frac{{{t(R.min(), 1)}}}{{{t(x['xi2'])}}}\right) = {t(x['Rk'], 1)}\ \mathrm{{kN}}")
        doc.eq(rf"P_{{adm}} = \frac{{R_k}}{{1{{,}}4}} = \frac{{{t(x['Rk'], 1)}}}{{{t(FS_XI, 1)}}} = {t(x['Padm'], 1)}\ \mathrm{{kN}}")
    doc.tab(["Critério", "Exigido", "Obtido", "Situação"], linhas_norma(c), "Verificação da NBR 6122 e da confiabilidade", "S é a solicitação. Os fatores da norma vêm de fontes secundárias e devem ser "
            "conferidos na edição vigente.", larguras=[6.4, 2.8, 3.2, 3.6])

    doc.h(1, "Análise dos resultados")
    doc.p("A planta mostra onde estão as estacas menos seguras. Quanto mais escuro o símbolo, maior a probabilidade de falha (pf).")
    doc.img(figs["planta"][1], figs["planta"][0])
    doc.p(f"As curvas a seguir relacionam o fator de segurança (FS) à probabilidade de falha (pf) para vários coeficientes de variação (CV) da resistência. Para o mesmo fator de segurança (FS), "
          f"quanto maior a dispersão, maior a probabilidade de falha (pf). O coeficiente de variação (CV) do projeto é {num(res.v_R, 3)}.")
    doc.img(figs["curvas"][1], figs["curvas"][0])
    if "comprimento" in figs:
        doc.p("A última análise repete o cálculo com todas as estacas no mesmo comprimento, até o limite das sondagens.")
        doc.img(figs["comprimento"][1], figs["comprimento"][0])
        ok = c.varredura[c.varredura[f"beta_{dist}"] >= c.alvo[1]]
        doc.p(f"O menor comprimento que atinge o alvo é {num(ok.comprimento.iloc[0], 1)} m." if len(ok) else
              f"Nenhum comprimento até {num(c.varredura.comprimento.max(), 1)} m, limite das sondagens, atinge o alvo.")
    pede = fs_para_beta(c.alvo[1], res.v_R, res.v_S, dist)
    if np.isfinite(pede):
        doc.p(f"Mantidas as dispersões, o fator de segurança (FS) médio necessário para o alvo é {num(pede)}, contra {num(res.fs)} do projeto.")

    doc.h(1, "Limitações")
    doc.lista(c.avisos + [
        "A carga do pilar é dividida igualmente entre as estacas, sem momentos, atrito negativo nem efeito de grupo.",
        "A probabilidade de falha (pf) é a de uma estaca isolada, e não a do bloco como sistema.",
        "O resultado de cada estaca não inclui a incerteza da distância até a sondagem." if not c.cravacao else "A nega mede a resistência no fim da cravação e não capta ganho ou perda com o tempo.",
        "O viés do método é uma média de banco de dados. O ideal é calibrá-lo com provas de carga da própria obra."])
    doc.h(1, "Conclusão")
    for x in c.conclusao:
        doc.p(x)

    doc.apendice("Resultados por estaca")
    doc.p(f"Estacas em ordem decrescente de probabilidade de falha (pf), distribuição {dist}.")
    ordem = d.sort_values(f"pf_{dist}", ascending=False)
    tem = not c.cravacao
    doc.tab(["Estaca", "Pilar", *(["Furo"] if tem else []), "Solicitação S (kN)", "Resistência R (kN)", "Fator de segurança (FS)", "Índice de confiabilidade (β)", "Probabilidade de falha (pf)"],
            [[x.estaca, x.pilar, *([x.furo] if tem else []), num(x.S, 0), num(x.R_previsto, 0), num(x.FS_previsto), num(getattr(x, f"beta_{dist}")), fpf(getattr(x, f"pf_{dist}"))] for x in ordem.itertuples()],
            "Resultados por estaca", "R é a resistência prevista e FS é o fator de segurança previsto, os dois sem o viés do método. β e pf incluem o viés.",
            larguras=[1.4, 1.2, *([1.4] if tem else []), 1.9, 1.9, 1.9, 2.2, 3.2])
    if tem:
        doc.apendice("Sondagens")
        for f in c.furos:
            doc.tab(["Profundidade (m)", "Índice de resistência à penetração (N_SPT)", "Solo"], [[num(z, 1), num(v, 0), s] for z, v, s in zip(f.prof, f.nspt, f.solo)],
                    f"Sondagem {f.nome}, boca na cota {num(f.cota)} m", fonte="dados do usuário")
    else:
        doc.apendice("Diário de cravação")
        doc.tab(["Estaca", "Peso do martelo (kN)", "Peso da estaca (kN)", "Altura de queda (m)", "Nega em dez golpes (mm)"],
                [[x.estaca, num(x.peso_martelo, 1), num(x.peso_estaca, 1), num(x.altura_queda), num(x.nega_10_golpes, 1)] for x in c.tabelas["cravacao"].itertuples()],
                "Diário de cravação", fonte="dados do usuário")
    return doc
