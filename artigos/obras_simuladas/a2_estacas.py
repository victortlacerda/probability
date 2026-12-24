"""Artigo 2: edifício sobre estacas pré-moldadas."""
from geotecnia.capacidade_estacas import capacidade

from . import figuras as F
from .base import *


def montar(r):
    res, L, v, op = r["res"], r["L"], r["varredura"], r["op"]
    n34 = len(res.estacas)
    nor, car = r["norma"], r["norma"]["caracteristica"]
    comp, f = r["comp"], r["comp"].form
    b = {x["n"]: x for x in r["blocos"]}
    exe, fraca = r["cravacao"], r["fraca"]
    baixas = exe.estacas[exe.estacas.FS < 2]
    ad = {a: x["raiz"] for a, x in v["alvos"].items()}
    bt = {float(x): float(y) for x, y in zip(v["x"], v["beta"])}
    tab = r["tab"].set_index("comprimento")
    cen = {x.nome: x.saidas["Capacidade de carga"] for x in r["cenarios"]}
    mc, ajl, ajn = r["mc"], r["ajuste"]["lognormal"], r["ajuste"]["normal"]
    assert ad[3.09].adotado == 11.0 and list(ad[3.09].recuos) == [11.5] and L == 12.0
    assert tab.v_R[11.5] > tab.v_R[11.0] and b[4]["indep_ductil"] < 1e-9 and b[4]["fragil"] > b[1]["estaca"]
    k = r["custo"]["casos"]
    d = Artigo("Confiabilidade de um estaqueamento: mais comprimento nem sempre dá mais segurança", "Estudo com obra simulada",
               "Reliability of a pile foundation: longer piles are not always safer",
               f"Este artigo aplica o fator de segurança (FS) probabilístico de Aoki a um estaqueamento simulado, com {n34} estacas pré-moldadas em 12 blocos e cinco sondagens. O critério de norma levou a estacas de {num(L, 0)} m, com FS médio de {num(res.fs_previsto)}, índice de confiabilidade (β) de {num(res.beta())} e probabilidade de falha (pf) de {pct(res.pf())}. "
               f"A confiabilidade não cresceu de forma contínua com o comprimento: de 11,0 m para 11,5 m, β caiu de {num(bt[11.0])} para {num(bt[11.5])}, porque parte das estacas passou a alcançar a areia e a dispersão das resistências aumentou. "
               f"A redundância dos blocos, enorme quando se supõem estacas independentes, praticamente some quando se considera a correlação do solo e do método. Na obra executada, o controle por nega apontou {len(baixas)} estacas com FS abaixo de 2.",
               f"This paper applies Aoki's probabilistic factor of safety (FS) to a simulated pile foundation with {n34} precast piles, 12 caps and five borings. The code criterion led to {L:.0f} m piles with mean FS = {res.fs_previsto:.2f}, reliability index = {res.beta():.2f} and probability of failure = {100 * res.pf():.3f}%. "
               f"Reliability did not grow steadily with length: from 11.0 m to 11.5 m the index fell from {bt[11.0]:.2f} to {bt[11.5]:.2f}, because some piles began to reach the sand layer and the scatter of resistances increased. "
               f"The redundancy of the caps, very large if piles are assumed independent, almost vanishes once soil and model correlation are considered. During construction, set measurements flagged {len(baixas)} piles with FS below 2.",
               ["estacas", "confiabilidade", "Aoki-Velloso", "bloco de coroamento", "nega"], ["piles", "reliability", "Aoki-Velloso", "pile cap", "pile set"],
               ("aoki75", "aoki02", "decourt", "teixeira", "nbr6122", "barros", "batista", "geo135", "ufpr"))
    d.h(1, "Introdução")
    d.ps("O fator de segurança (FS) global de uma estaca compara uma resistência calculada com uma carga. Aoki (2002) mostrou que essa conta esconde a dispersão das duas populações, a das resistências e a das cargas. Barros et al. (2010) e Batista, Rubatino e Duarte (2022) aplicaram a ideia a estaqueamentos.",
         "Este artigo leva o método a uma obra simulada, do projeto à cravação, e responde a três perguntas. O comprimento que atende à norma é o mesmo que atende a um risco escolhido? Quanto vale a redundância de um bloco com várias estacas? O que o controle de cravação revela sobre o risco da obra pronta?",
         "**A obra é fictícia.** Sondagens, cargas, negas e custos foram gerados por computador para mostrar o método, e os resultados não valem como parâmetro para outra obra.")
    d.h(1, "A obra simulada")
    d.p(f"O edifício tem 12 pilares, com cargas de {num(r['cargas'].iloc[:, 1:].sum(axis=1).min(), 0)} a {num(r['cargas'].iloc[:, 1:].sum(axis=1).max(), 0)} kN. As {n34} estacas são pré-moldadas de concreto, com 40 cm de diâmetro, em blocos de duas, três e quatro estacas espaçadas de 1,20 m. Cinco sondagens de simples reconhecimento (SPT) mostram argila arenosa até 6 m, silte arenoso até 13 m e areia siltosa abaixo (Figura 1). O topo das estacas fica cerca de 1 m abaixo do terreno.")
    d.img(F.obra_estacas(r), "Locação das estacas e sondagens")
    d.tab(["Furo"] + [f"{z} m" for z in (2, 4, 6, 8, 10, 12, 13, 14, 16)], [[x.nome] + [num(x.nspt[z - 1], 0) for z in (2, 4, 6, 8, 10, 12, 13, 14, 16)] for x in r["furos"]], "Índice N das sondagens em algumas profundidades")
    d.h(1, "Método")
    termos(d, ("FS", "pf", "beta", "CV", "SPT", "M", "alfa", "FOSM", "PEM", "FORM", "MC", "IS"))
    d.p("A resistência vem do método de Aoki e Velloso (1975), aplicado estaca por estaca com a sondagem mais próxima e com a ponta em três cotas: a prevista, 1 m acima e 1 m abaixo:")
    d.eq(r"R = \frac{K N_p}{F_1} A_p + \sum \frac{\alpha K N_l}{F_2}\,U\,\Delta L")
    d.p("O conjunto dos valores de todas as estacas forma a população de resistências, com média e coeficiente de variação; as cargas formam a outra. Na equação, v é o coeficiente de variação, com índice R para as resistências e S para as cargas. Com as duas populações lognormais, a relação entre FS e β é direta:")
    d.eq(r"\beta = \frac{\ln\left(FS\,\sqrt{\frac{1+v_S^2}{1+v_R^2}}\right)}{\sqrt{\ln\left[(1+v_R^2)(1+v_S^2)\right]}}")
    d.p(f"A dispersão da resistência junta a do solo ({num(res.v_solo, 3)}) e a do método ({num(op.vies_cv)}). A segunda foi calculada no projeto com 18 ensaios de carregamento dinâmico em estacas pré-moldadas da Baixada Santista, publicados na revista Geotecnia (2015). A média do fator de modelo foi limitada a 1.")
    metodo_comum(d, r"g = R - S")
    ferramentas(d, [["0 e 1", "Ajuste de distribuições e métodos de confiabilidade", "População de resistências e estaca média"], ["3", "Fator de segurança probabilístico de Aoki", "Estaqueamento inteiro, verificação de norma e controle por nega"], ["4", "Monte Carlo de cenários", "Carga, solo fraco, escavação e provas de carga"],
                    ["5", "Comparador de métodos e fatores parciais", "Estaca média"], ["7", "Projeto inverso, custo × risco e bloco como sistema", "Comprimento para cada β e blocos de uma a quatro estacas"], ["10", "Superfície de resposta", "Teste contra o cálculo direto"]])
    d.h(1, "Resultados")
    d.h(2, "Comprimento pelo critério de norma")
    d.p(f"A NBR 6122 (ABNT, 2022) foi aplicada por dois caminhos: FS de pelo menos 2 em cada estaca e resistência característica, que considera a média e o mínimo das {car['n']} sondagens. O menor comprimento que atende aos dois é {num(L, 0)} m. Nele, o menor FS é {num(nor['fs_min'])}, na estaca {nor['estaca_critica']}, e a carga admissível característica é {num(car['Padm'], 0)} kN, para uma carga máxima de {num(car['S_max'], 0)} kN.")
    sel = [9, 10, 11, 11.5, 12, 13, 14]
    d.tab(["Comprimento (m)", "FS médio", "CV da resistência", "β", "pf", "Atende à norma"], [[num(x, 1), num(tab.FS_previsto[x]), num(tab.v_R[x], 3), num(tab.beta_lognormal[x]), pct(tab.pf_lognormal[x]), "sim" if r["atende"][x] else "não"] for x in sel], "Estaqueamento em função do comprimento", larguras=[2.4, 1.6, 2.4, 1.4, 2.6, 2.2])
    d.p(f"Com {num(L, 0)} m, o estaqueamento tem FS médio de {num(res.fs_previsto)}, β de {num(res.beta())} e pf de {pct(res.pf())}. O FS sobe em todas as linhas da Tabela 4, mas β cai de 11,0 m para 11,5 m. Nesse trecho, a ponta de parte das estacas, na cota 1 m mais funda, entra na areia. A média sobe, e a dispersão sobe mais: o CV passa de {num(tab.v_R[11.0], 3)} para {num(tab.v_R[11.5], 3)}.")
    d.h(2, "Distribuição das resistências e simulação")
    d.p(f"A lognormal descreve melhor a população de resistências: no teste de Anderson-Darling, a normal tem p de {num(ajn.ad_p, 3)} e é rejeitada a 5%, enquanto a lognormal tem p de {num(ajl.ad_p, 3)}.")
    d.img(F.painel(lambda a: _populacao(a, r), F.histograma(r["cenarios"], "Capacidade de carga", ["Caso base", "Carga maior (G +10%, Q +50%)"], 5.5)), "Populações de carga e resistência e efeito da carga maior na estaca média")
    d.p(f"A simulação direta do estaqueamento, que sorteia as estacas reais em vez de uma lognormal ajustada, deu pf de {pct(mc['pf'])}, cerca de {num(res.pf() / mc['pf'], 0)} vezes menor que a fórmula. A diferença tem explicação: parte da dispersão vem de estacas mais fortes que a média, e a fórmula trata essa sobra como se fosse risco. Aqui a fórmula foi conservadora. Com furos fracos fora da curva, o erro seria no sentido oposto.")
    d.h(2, "Efeito do método semiempírico")
    d.tab(["Método", "Resistência média (kN)", "CV do método", "FS médio", "β", "pf"], [[m, num(x["R"], 0), num(x["vies"][1]), num(x["FS"]), num(x["beta"]), pct(x["pf"])] for m, x in r["metodos"].items()], f"Mesma obra por três métodos, com estacas de {num(L, 0)} m", "o CV de Aoki-Velloso e o de Teixeira vêm de 18 ensaios em pré-moldadas; o de Décourt-Quaresma é um valor de partida, sem calibração para esse tipo de estaca. Médias do fator de modelo limitadas a 1.", larguras=[2.8, 2.6, 2, 1.6, 1.4, 2.4])
    mt = r["metodos"]
    d.p(f"A troca de Aoki e Velloso (1975) por Décourt e Quaresma (1978) levaria β de {num(mt['Aoki-Velloso']['beta'])} a {num(mt['Décourt-Quaresma']['beta'])}. O método de Teixeira (1996) fica entre os dois. Boa parte da queda com Décourt e Quaresma (1978) vem do CV de 0,30, adotado por falta de ensaios, e não do método em si. Sem calibração, a comparação entre métodos mede também o que se desconhece de cada um.")
    d.h(2, "Estaca média: comparação de métodos e cenários")
    tab_metodos(d, comp, "Quatro métodos de confiabilidade para a estaca média", "erro em β medido contra a amostragem por importância.")
    par = {p.nome: p for p in r["parciais"]}
    d.p(f"FOSM e PEM erraram β em mais de 1 ponto, por tratarem a margem como normal. O FORM ficou a {num(abs(comp.linhas[2].erro_beta))}. No ponto de projeto, o solo entrega {num(100 * par['solo'].fator, 0)}% da resistência média e o método, {num(100 * par['resistencia'].fator, 0)}%. O solo pesa {pct(f.importancia['solo'])} da incerteza e o método, {pct(f.importancia['resistencia'])}.")
    d.tab(["Cenário", "FS médio", "β", "pf"], [[n_, num(s.fs_medios), num(s.beta), pct(s.pf)] for n_, s in cen.items()], "Cenários da estaca média, com perfil simplificado em duas camadas", "o modelo de cenários simplifica o perfil, e por isso o caso base difere da análise estaca por estaca.", larguras=[7, 2, 2, 3])
    pc = cen["Com provas de carga"]
    d.p(f"O pior cenário é o de solo 25% mais fraco, com pf de {pct(cen['Solo 25% mais fraco'].pf)}. Provas de carga que reduzissem o CV do método de 0,17 para 0,08 levariam β de {num(cen['Caso base'].beta)} a {num(pc.beta)} sem mudar o projeto.")
    d.h(2, "O bloco como sistema")
    d.p("Em um bloco, a carga de uma estaca que falha passa para as vizinhas. O cálculo considerou dois comportamentos extremos: dúctil, em que a estaca mantém a carga última, e frágil, em que perde tudo. A correlação entre estacas vem do solo, com escala de flutuação horizontal de 50 m (hipótese), e do erro do método, comum a todas.")
    d.tab(["Estacas no bloco", "Independentes, dúctil", "Independentes, frágil", "Correlacionadas, dúctil", "Correlacionadas, frágil"], [[str(n_), *(pct(x[q]) for q in ("indep_ductil", "indep_fragil", "ductil", "fragil"))] for n_, x in b.items()], "Probabilidade de falha do bloco", larguras=[1.6, 3, 2.6, 2.8, 2.8])
    d.p(f"Com estacas independentes e dúcteis, a pf do bloco de quatro cai para {pct(b[4]['indep_ductil'])}. Com a correlação, ela é de {pct(b[4]['ductil'])}, quase a de uma estaca isolada ({pct(b[1]['estaca'])}). No caso frágil, o bloco de quatro é {num(b[4]['fragil'] / b[1]['estaca'], 1)} vezes pior que a estaca isolada. As estacas de um bloco tendem a ser todas boas ou todas ruins, e contar com redundância seria contra a segurança.")
    d.p(f"Para o conjunto dos 12 blocos, no caso frágil e correlacionado, a probabilidade de falhar ao menos um fica entre {pct(r['serie']['cornell'][0])} e {pct(r['serie']['cornell'][1])}, conforme a dependência entre blocos.")
    d.h(2, "Projeto inverso e custo do risco")
    tab_inverso(d, v, "Comprimento (m)", 1, "Comprimento da estaca média para cada β exigido")
    d.img(F.painel(F.curva_beta([("Estaca média", v["x"], v["beta"])], (2.33, 3.09, 3.8), "Comprimento (m)", adotados=[(L, bt[L], "norma")]), F.curva_custo(v, r["custo"], "Comprimento (m)")), "Confiabilidade e custo esperado em função do comprimento")
    d.p(f"O alvo de 3,09 é atendido com {num(ad[3.09].adotado, 1)} m, 1 m a menos que pela norma. Com 11,5 m deixa de ser atendido (β de {num(bt[11.5])}) e volta a ser com 12,0 m. Quem procurasse o comprimento só por tentativa crescente pararia em 11,0 m sem notar que uma cravação 0,5 m mais longa não mantém o alvo. "
        f"Por isso, o comprimento de projeto não deveria ficar nesse trecho. O valor de {num(L, 0)} m, exigido pela norma, é preferível.")
    d.p(f"Com custo hipotético de R$ 2.500 por estaca mais R$ 230 por metro, o menor custo esperado ocorre em {num(k[0]['x'], 1)} m para falha de {reais(k[0]['cf'])} e em {num(k[1]['x'], 1)} m para {reais(k[1]['cf'])} e {reais(k[2]['cf'])}.")
    d.p(f"A superfície de resposta reproduziu o β direto ({num(r['rsm']['beta'])} contra {num(r['rsm']['beta_direto'])}) com {r['rsm']['aval']} cálculos. O acordo era esperado, porque a função de falha é um polinômio de segundo grau nas quatro variáveis.")
    d.h(2, "Controle da obra executada")
    d.p("Na execução simulada, cada estaca recebeu uma resistência verdadeira sorteada e uma nega medida com erro. A resistência foi estimada pela fórmula de Brix, com redutor de 0,40 usado no projeto para a mobilização da resistência:")
    d.eq(r"R = \phi\,\frac{W_r^2\,W_p\,h}{(W_r+W_p)^2\,s}")
    d.p(f"O martelo pesa {num(40, 0)} kN e cai de 0,80 m; a estaca pesa {num(r['Wp'], 1)} kN. O FS médio medido foi {num(exe.fs)}, próximo do previsto. No entanto, {len(baixas)} das {n34} estacas ficaram abaixo de 2. A pior é a {fraca.estaca}, com {num(fraca.R_previsto, 0)} kN, FS de {num(fraca.FS)} e pf de {pct(fraca.pf_lognormal)}.")
    d.tab(["Estaca", "Nega (mm/10 golpes)", "Resistência (kN)", "Carga (kN)", "FS"], [[e.estaca, num(float(r["nega"].set_index("estaca").nega_10_golpes[e.estaca]), 1), num(e.R_previsto, 0), num(e.S, 0), num(e.FS, 3)] for _, e in baixas.sort_values("FS").iterrows()], "Estacas com fator de segurança abaixo de 2 pela nega")
    d.p("A média esconderia o problema. A ação indicada é recravar ou ensaiar essas estacas antes de concretar os blocos, começando pela de menor FS.")
    d.h(1, "Discussão e limites")
    d.ps("Os valores de correlação espacial, de comportamento frágil ou dúctil e de custo são hipóteses. O CV do método vem de poucos ensaios de uma única região e não deve ser transportado para outra obra sem provas de carga locais.",
         "A fórmula dinâmica é imprecisa e serve para comparar estacas da mesma obra, não para substituir prova de carga. Recalque, efeito de grupo e atrito negativo não foram tratados, porque ainda não há módulos para eles no projeto. Os fatores mínimos devem ser conferidos na edição vigente da NBR 6122 (ABNT, 2022).")
    d.h(1, "Conclusão")
    d.ps(f"O critério de norma levou a {num(L, 0)} m e a pf de {pct(res.pf())}. O comprimento que atende a β de 3,09 seria 11,0 m, mas a curva cai logo depois, quando parte das pontas alcança a areia. Verificar um único comprimento não revelaria isso; a varredura revelou.",
         "A redundância dos blocos só aparece quando se supõem estacas independentes. Com a correlação do solo e do método, um bloco de quatro estacas tem quase o mesmo risco de uma estaca sozinha.",
         f"O controle por nega encontrou {len(baixas)} estacas abaixo do mínimo em uma obra cuja média estava adequada. O FS probabilístico é útil no projeto, e o controle estaca por estaca continua indispensável.")
    e = res.estacas.set_index("estaca").loc[nor["estaca_critica"]]
    fu = next(x for x in r["furos"] if x.nome == e.furo)
    topo = fu.cota - op.cota_arrasamento
    c = [capacidade(fu, op.estaca, op.metodo, topo, topo + L, q) for q in (-1, 0, 1)]
    q = c[1]
    dt = q.detalhe
    lat = sum(x["K"] * 1000 / 1000 * x["alfa"] * x["N"] / dt["F2"] * dt["U"] * x["dz"] for x in dt["trechos"])
    assert abs(lat / q.lateral - 1) < 1e-6 and abs(dt["K"] * dt["Np"] / dt["F1"] * dt["Ap"] / q.ponta - 1) < 1e-6
    med = sum(float(x.ponta + x.lateral) for x in c) / 3
    assert abs(med / e.R_previsto - 1) < 1e-6
    d.apendice(f"Memória de cálculo da estaca {nor['estaca_critica']}")
    d.p(f"Passo 1. A sondagem mais próxima é a {e.furo}. O topo da estaca fica a {num(topo)} m de profundidade e a ponta, a {num(topo + L)} m, em {dt['solo_ponta']}. Área da ponta e perímetro:")
    d.eq(rf"A_p = \frac{{\pi \times {t(.4)}^2}}{{4}} = {t(dt['Ap'], 4)}\ \mathrm{{m^2}}, \qquad U = \pi \times {t(.4)} = {t(dt['U'], 3)}\ \mathrm{{m}}")
    d.p(f"Passo 2. Resistência de ponta na cota prevista, com K de {num(dt['K'], 0)} kPa, N de {num(dt['Np'], 0)} e F₁ de {num(dt['F1'], 1)}:")
    d.eq(rf"R_p = \frac{{{t(dt['K'], 0)} \times {t(dt['Np'], 0)}}}{{{t(dt['F1'], 1)}}} \times {t(dt['Ap'], 4)} = {t(q.ponta, 1)}\ \mathrm{{kN}}")
    d.p(f"Passo 3. Resistência lateral, somada metro a metro com F₂ de {num(dt['F2'], 1)}:")
    d.tab(["Profundidade (m)", "Solo", "N", "K (kPa)", "α", "ΔL (m)", "Atrito (kN)"], [[num(x["prof"], 0), x["solo"], num(x["N"], 0), num(x["K"], 0), num(x["alfa"], 3), num(x["dz"], 1), num(x["Rl"], 1)] for x in dt["trechos"]] + [["**Soma**", "", "", "", "", num(L, 1), f"**{num(q.lateral, 1)}**"]], "Resistência lateral por metro", larguras=[2.4, 2.8, 1, 1.6, 1.4, 1.6, 2])
    d.p("Passo 4. Resistência média das três cotas de ponta:")
    d.eq(rf"R = \frac{{{'+'.join(t(x.ponta + x.lateral, 1) for x in c)}}}{{3}} = {t(med, 1)}\ \mathrm{{kN}}")
    d.p("Passo 5. Fator de segurança, com a carga permanente e a variável divididas pelas estacas do bloco:")
    d.eq(rf"FS = \frac{{{t(med, 1)}}}{{{t(e.G, 1)}+{t(e.Q, 1)}}} = {t(e.FS_previsto)}")
    d.p("Passo 6. Dispersão e índice de confiabilidade do estaqueamento, com as médias e os CV das duas populações:")
    d.eq(rf"v_R = \sqrt{{{t(res.v_solo, 3)}^2+{t(op.vies_cv, 2)}^2+({t(res.v_solo, 3)}\times{t(op.vies_cv, 2)})^2}} = {t(res.v_R, 3)}, \qquad v_S = {t(res.v_S, 3)}")
    bb = math.log(res.fs_previsto * math.sqrt((1 + res.v_S ** 2) / (1 + res.v_R ** 2))) / math.sqrt(math.log((1 + res.v_R ** 2) * (1 + res.v_S ** 2)))
    vr = math.sqrt(res.v_solo ** 2 + op.vies_cv ** 2 + (res.v_solo * op.vies_cv) ** 2)
    assert abs(bb - res.beta()) < 1e-6 and abs(vr - res.v_R) < 6e-4, (bb, res.beta(), vr, res.v_R)
    d.eq(rf"\beta = \frac{{\ln\left({t(res.fs_previsto, 3)}\,\sqrt{{\frac{{1+{t(res.v_S, 3)}^2}}{{1+{t(res.v_R, 3)}^2}}}}\right)}}{{\sqrt{{\ln\left[(1+{t(res.v_R, 3)}^2)(1+{t(res.v_S, 3)}^2)\right]}}}} = {t(res.beta())}")
    return d


def _populacao(a, r):
    import numpy as np
    e = r["res"].estacas
    a.hist(e.S, 8, density=True, color=F.LARANJA, alpha=.6, label="Cargas")
    a.hist(e.R_previsto, 10, density=True, color=F.AZUL, alpha=.55, label="Resistências")
    g = np.linspace(700, 2600, 200)
    a.plot(g, r["ajuste"]["lognormal"].variavel.pdf(g), color=F.ESC, lw=1.2, label="Lognormal")
    F.eixos(a, "Força por estaca (kN)", "Densidade", "Populações", None)
    a.set_yticks([])
    a.legend(frameon=False, fontsize=8)
