"""Artigo 4: cortina de estacas em balanço."""
from . import figuras as F
from .base import *

ROT = {"c1": "Coesão c'₁", "phi1": "Atrito φ'₁", "phi2": "Atrito φ'₂", "gama1": "Peso γ₁", "q": "Sobrecarga q", "MR": "Resistência da estaca", "Mp": "Fator M do passivo"}


def montar(r):
    D, H, x, vs, m = r["D"], r["H"], r["det"], r["vs"], r["modos"]
    P, Q = m
    fo, v, va = r["form"], r["varredura"], r["varredura_agua"]
    cj = "Conjunto (qualquer verificação)"
    cens = {c.nome: c.saidas for c in r["cenarios"]}
    base, ag1, ag2, sob, dob = cens.values()
    ad, aa = ({a: y["raiz"].adotado for a, y in w["alvos"].items()} for w in (v, va))
    k = r["custo"]["casos"]
    imp = fo[P].importancia
    sv = r["sem_vies"]
    n, bit = r["arm"]
    assert fo[P].beta < 2 < fo[Q].beta and sob[cj].pf > .2 and ad[3.09] > D and imp["Mp"] + imp["phi2"] > .85
    d = Artigo("Confiabilidade de uma cortina de estacas em balanço: o que o fator de segurança 1,5 na ficha realmente garante", "Estudo com obra simulada",
               "Reliability of a cantilever pile wall: what a factor of safety of 1.5 on embedment really provides",
               f"Este artigo avalia uma cortina de estacas em balanço simulada, com escavação de {num(H, 0)} m. A ficha de {num(D)} m foi dimensionada com fator de segurança (FS) de 1,5 no empuxo passivo. Consideradas as incertezas, o índice de confiabilidade (β) da ficha é só {num(fo[P].beta)}, com probabilidade de falha (pf) de {pct(fo[P].pf)}. A flexão da estaca é mais segura, com β de {num(fo[Q].beta)}. "
               f"O atrito do solo abaixo da escavação e o erro do modelo de empuxo passivo somam {pct(imp['Mp'] + imp['phi2'])} da incerteza da ficha. Escavar 0,40 m além do projeto eleva a pf para {pct(sob[cj].pf)}. Para β de 3,09, a ficha precisaria ter {num(ad[3.09])} m, ou {num(aa[3.09])} m com 1 m de água retida atrás da cortina.",
               f"This paper assesses a simulated cantilever pile wall supporting a {H:.0f} m deep excavation. The {D:.2f} m embedment was designed with a factor of safety (FS) of 1.5 on passive earth pressure. Once uncertainties are considered, the reliability index of the embedment is only {fo[P].beta:.2f}, with a probability of failure of {100 * fo[P].pf:.1f}%. Pile bending is safer, with an index of {fo[Q].beta:.2f}. "
               f"The friction angle below the excavation and the error of the passive pressure model add up to {100 * (imp['Mp'] + imp['phi2']):.0f}% of the uncertainty. Excavating 0.40 m deeper than designed raises the probability of failure to {100 * sob[cj].pf:.0f}%. For an index of 3.09 the embedment would have to be {ad[3.09]:.2f} m, or {aa[3.09]:.2f} m with 1 m of water retained behind the wall.",
               ["cortina de estacas", "ficha", "confiabilidade", "empuxo passivo", "sobre-escavação"], ["pile wall", "embedment", "reliability", "passive pressure", "over-excavation"], ("rankine", "nbr6118", "en1997", "ditlevsen", "appcortina"))
    d.h(1, "Introdução")
    d.ps("A cortina em balanço se sustenta só pelo solo abaixo da escavação. O projeto usual calcula a ficha, isto é, o comprimento enterrado, com fator de segurança (FS) no empuxo passivo e um acréscimo de 20%. A estaca é dimensionada depois, com o momento máximo.",
         "Este artigo mede o risco que sobra e responde a três perguntas. A ficha com FS de 1,5 é tão segura quanto parece? Quem controla a segurança, a ficha ou a flexão? Quanto custam, em risco, a água retida e a escavação além do previsto?",
         "**A obra é fictícia.** Terreno, ensaios e custos foram gerados por computador para mostrar o método, e os resultados não valem como parâmetro para outra obra.")
    d.h(1, "A obra simulada")
    d.p(f"Uma escavação de {num(H, 1)} m para um subsolo é contida por estacas de {num(100 * r['d'], 0)} cm de diâmetro, com eixos a cada {num(r['s'])} m. A primeira camada, uma argila arenosa, vai até {num(r['geo']['t1'], 1)} m. Abaixo há areia siltosa, sem coesão. O nível d'água (NA) está na cota da escavação dos dois lados, e a sobrecarga média na superfície é de 10 kPa (Figura 1).")
    d.img(F.obra_cortina(r), "Seção da cortina e diagramas de empuxo")
    lab = r["lab"]
    d.p(f"A investigação simulada tem 12 ensaios por camada. A Figura 2 mostra os da areia siltosa e os da coesão da camada de cima.")
    d.img(F.ensaios(lab, (("phi2", "Atrito da areia siltosa φ'₂ (°)"), ("c1", "Coesão da camada 1 c'₁ (kPa)"))), "Ensaios simulados e distribuições ajustadas")
    tab_variaveis(d, vs, {"c1": (ROT["c1"] + " (kPa)", 1, "Ensaios simulados"), "phi1": (ROT["phi1"] + " (°)", 1, "Ensaios simulados"), "phi2": (ROT["phi2"] + " (°)", 1, "Ensaios simulados"), "gama1": (ROT["gama1"] + " (kN/m³)", 1, "Hipótese"), "q": (ROT["q"] + " (kPa)", 0, "Hipótese"),
                          "MR": (ROT["MR"] + " (kN·m)", 0, "Seção; CV por hipótese"), "Mp": (ROT["Mp"], 2, "Hipótese, sem calibração")}, "Variáveis da cortina", "CV é o coeficiente de variação, isto é, o desvio padrão dividido pela média. Correlação adotada entre c'₁ e φ'₁: −0,40.")
    d.h(1, "Método")
    termos(d, ("FS", "pf", "beta", "CV", "M", "alfa", "FOSM", "PEM", "FORM", "MC", "RSM", "NA"))
    d.p("O cálculo repete o método do aplicativo cortina-e-muro (Lacerda, 2026): empuxos de Rankine (1857) e equilíbrio de momentos em um ponto C, situado à profundidade teórica Z abaixo da escavação. A ficha de projeto é 1,2 Z, e o acréscimo cobre a reação que o método concentra em C:")
    d.eq(r"FS_{ficha} = \frac{M_{passivo}(Z)}{M_{ativo}(Z)}, \quad Z = \frac{D}{1{,}2}, \qquad FS_{flex\~{a}o} = \frac{M_R}{M_{max}\,s}")
    d.p("Para este estudo, o método foi escrito em uma forma que calcula milhões de cortinas de uma vez. A nova versão foi conferida com o motor original em 200 casos sorteados, com e sem água. A maior diferença relativa ficou abaixo de 0,001% na ficha e no momento máximo.")
    metodo_comum(d, r"g_1 = FS_{ficha}-1, \qquad g_2 = FS_{flex\~{a}o}-1, \qquad g = \min(g_1,\ g_2)")
    ferramentas(d, [["0 e 1", "Ajuste de distribuições, métodos de confiabilidade e sistemas", "Ensaios, β de cada modo e pf do conjunto"], ["3", "Fator de segurança probabilístico em estacas (Aoki)", "Não se aplica; ver o artigo de estacas"], ["4", "Monte Carlo de cenários", "Água, escavação além do projeto e sobrecarga"],
                    ["5", "Comparador de métodos e fatores parciais", "Ficha e flexão"], ["7", "Projeto inverso e custo × risco", "Ficha para cada β, com e sem água"], ["10", "Superfície de resposta", "Uma superfície por modo"]])
    d.h(1, "Resultados")
    d.h(2, "Projeto convencional e confiabilidade")
    d.p(f"Nos valores médios, o equilíbrio exige Z de {num(r['Z1'])} m. Com o empuxo passivo dividido por 1,5, Z sobe para {num(r['Z15'])} m, e a ficha 1,2 Z foi arredondada para {num(D)} m. O momento máximo é de {num(x['Mmax'], 0)} kN·m por metro, a {num(x['zm'])} m abaixo da escavação, ou {num(r['Mk'], 0)} kN·m por estaca. "
        f"Com concreto de {num(r['fck'], 0)} MPa, {n} barras de {num(bit, 0)} mm e os coeficientes da NBR 6118 (ABNT, 2023), a estaca resiste a {num(r['MRd'], 0)} kN·m, acima dos {num(1.4 * r['Mk'], 0)} kN·m de cálculo.")
    d.tab(["Verificação", "FS mínimo", "FS médio", "β", "pf"], [["Ficha", "1,5", num(x[P]), num(fo[P].beta), pct(fo[P].pf)], ["Flexão da estaca", "1,4", num(x[Q]), num(fo[Q].beta), pct(fo[Q].pf)]], "Duas verificações da cortina projetada", "na flexão, o FS médio usa resistências médias dos materiais; 1,4 é o coeficiente de ponderação das ações.", larguras=[4, 2, 2, 1.6, 2])
    d.p(f"A ficha governa. O sistema em série dos dois modos tem pf de {pct(r['sistema']['ditlevsen'][0])} pelos limites de Ditlevsen (1979), praticamente igual à da ficha. A flexão acrescenta pouco porque é bem mais segura e porque os dois modos têm correlação de {num(r['R'][0][1])}: o solo que ameaça a ficha também aumenta o momento.")
    d.p(f"O muro de arrimo desta série tem o mesmo FS de 1,5 no deslizamento e pf menor que 0,1%. Parte da diferença vem do erro de modelo, incluído aqui e não no muro. Sem ele, a ficha teria β de {num(sv.beta)} e pf de {pct(sv.pf)}, ainda pior que o muro. O empuxo passivo varia muito com o atrito, e a ficha depende só dele.")
    o = sorted(imp, key=imp.get, reverse=True)[:6]
    im2 = fo[Q].importancia
    o2 = sorted(im2, key=im2.get, reverse=True)[:6]
    d.img(F.painel(F.barras([ROT[a] for a in o], [100 * imp[a] for a in o], "Parcela da incerteza (%)", "Ficha", 0), F.barras([ROT[a] for a in o2], [100 * im2[a] for a in o2], "Parcela da incerteza (%)", "Flexão da estaca", 0)), "Peso de cada variável nos dois modos de falha")
    d.p(f"Na ficha, pesam o erro do modelo ({pct(imp['Mp'])}) e o atrito da areia siltosa ({pct(imp['phi2'])}). Na flexão, a sobrecarga assume o primeiro lugar, com {pct(im2['q'])}. A resistência da própria estaca conta pouco ({pct(im2['MR'])}).")
    d.h(2, "Comparação dos métodos de confiabilidade")
    tab_metodos(d, r["comp"][P], "Quatro métodos para a ficha", "erro em β medido contra a simulação.")
    q = {y.nome: y for y in r["formas"]}
    d.p(f"O FORM ficou a {num(abs(r['comp'][P].linhas[2].erro_beta))} da simulação. FOSM e PEM erraram cerca de {num(abs(r['comp'][P].linhas[0].erro_beta), 1)}, menos que em casos de pf baixa, pois perto do centro da distribuição a forma da curva importa menos. O FOSM varia de {num(q['FS - 1'].fosm)} a {num(q['ln FS'].fosm)} conforme a escrita da função de falha, e o FORM dá {num(q['FS - 1'].form)} em todas.")
    par = {p.nome: p for p in r["parciais"]}
    d.p(f"No ponto de projeto da ficha, o atrito da areia é {num(par['phi2'].projeto, 1)}° e o empuxo passivo é {num(100 * par['Mp'].fator, 0)}% do calculado. As outras variáveis ficam perto da média.")
    d.h(2, "Cenários")
    d.tab(["Cenário", "FS da ficha", "FS da flexão", "β do conjunto", "pf do conjunto"], [[a, num(s[P].fs_medios), num(s[Q].fs_medios), num(s[cj].beta), pct(s[cj].pf)] for a, s in cens.items()], "Cortina em cinco cenários", "FS com todas as variáveis na média.", larguras=[5.4, 2, 2, 2.2, 2.4])
    d.img(F.painel(F.histograma(r["cenarios"], P, ["Caso base", "Escavação 0,40 m abaixo do projeto"], 3.2), F.barras(["Caso base", "Água a 1 m", "Água a 2 m", "Escavação\n+0,40 m", "Sobrecarga\nem dobro"], [s[cj].beta for s in cens.values()], "Índice de confiabilidade (β)", "Conjunto", marcas=(2.33,))), "Efeito dos cenários na cortina")
    d.p(f"Escavar 0,40 m além do projeto reduz a ficha e aumenta a altura ao mesmo tempo. O FS cai para {num(sob[P].fs_medios)} e a pf vai a {pct(sob[cj].pf)}. O valor de 0,40 m é 10% da altura, a sobre-escavação que o Eurocódigo 7 indica para cortinas em balanço, com limite de 0,50 m (CEN, 2004). "
        f"Um metro de água retida leva a pf a {pct(ag1[cj].pf)}, e 2 m levam a cortina ao limite, com FS de {num(ag2[P].fs_medios)}. Sobrecarga em dobro leva a {pct(dob[cj].pf)}.")
    d.h(2, "Projeto inverso e custo do risco")
    d.tab(["β exigido", "Ficha sem água retida (m)", "Ficha com 1 m de água (m)", "pf por simulação, sem água"], [[num(a), num(ad[a]), num(aa[a]), pct(v["alvos"][a]["conferencia"].pf)] for a in ad], "Ficha para cada β exigido")
    d.img(F.painel(F.curva_beta([("Sem água retida", v["x"], v["beta"]), ("Água a 1 m", va["x"], va["beta"])], (2.33, 3.09, 3.8), "Ficha D (m)", adotados=[(D, fo[P].beta, "projeto")]), F.curva_custo(v, r["custo"], "Ficha D (m)", "mil reais por metro")), "Confiabilidade e custo esperado em função da ficha")
    d.p(f"Para β de 2,33 seriam necessários {num(ad[2.33])} m de ficha, e para 3,09, {num(ad[3.09])} m, {num(100 * (ad[3.09] / D - 1), 0)}% a mais que no projeto. Com preço hipotético de R$ 260 por metro de estaca, a ficha de menor custo esperado é de {num(k[0]['x'])} m mesmo para uma falha barata, de {reais(k[0]['cf'])} por metro de cortina, e chega a {num(k[2]['x'])} m para {reais(k[2]['cf'])}. Nos três casos ela é maior que a do projeto convencional.")
    rs = r["rsm"]
    d.p(f"A superfície de resposta deu β de {num(rs[P]['beta'])} para a ficha, com {rs[P]['aval']} cálculos, contra {num(rs[P]['beta_direto'])} do cálculo direto, e de {num(rs[Q]['beta'])} contra {num(rs[Q]['beta_direto'])} na flexão. O número de cálculos é próximo do que o FORM direto usa, porque há sete variáveis. O ganho só existiria com um programa de elementos finitos no lugar da fórmula.")
    d.h(1, "Discussão e limites")
    d.ps("O CV de 0,15 do empuxo passivo é uma hipótese e responde por quase metade da incerteza da ficha. Instrumentar a cortina e comparar deslocamentos e empuxos com os calculados é o caminho para reduzi-lo.",
         "Rankine despreza o atrito entre estaca e solo, o que subestima o empuxo passivo. Parte do risco calculado é, portanto, conservadorismo do método, e a média 1 do fator de modelo pode ser baixa. A pf deve ser lida como comparação entre soluções, não como frequência esperada de rupturas.",
         "O estudo não calcula deslocamentos, que costumam limitar cortinas em balanço perto de edificações, nem a estabilidade global, o cisalhamento da estaca ou a percolação. O módulo de deslocamentos e recalques ainda não existe no projeto. Os coeficientes específicos de estacas moldadas no local, da NBR 6122, também devem ser aplicados em um projeto real.")
    d.refs.append(REFS["nbr6122"])
    d.h(1, "Conclusão")
    d.ps(f"O FS de 1,5 na ficha deixou uma pf de {pct(fo[P].pf)} nesta obra, acima da faixa de 0,1% a 1% usada como referência. A ficha governa, e reforçar a armadura não reduziria o risco do conjunto.",
         f"A ficha de {num(ad[3.09])} m atenderia a β de 3,09. Tão importante quanto isso é controlar a cota de escavação e drenar o solo atrás da cortina, já que 0,40 m a mais de escavação ou 1 m de água levam a pf a mais de {num(100 * min(sob[cj].pf, ag1[cj].pf) // 5 * 5, 0)}%.",
         "Se a obra não puder garantir esses controles, a comparação deve incluir uma linha de tirantes ou escoras, que muda o mecanismo de falha.")
    g = r["geo"]
    d.apendice("Memória de cálculo da cortina")
    d.p("Passo 1. Coeficientes de empuxo de Rankine nas duas camadas:")
    d.eq(rf"K_{{a1}} = {t(x['K1'], 3)}, \qquad K_{{a2}} = {t(x['K2'], 3)}, \qquad K_{{p2}} = \frac{{1}}{{K_{{a2}}}} = {t(x['Kp'], 3)}")
    d.p("Passo 2. Empuxo ativo acima da escavação. A tração na camada coesiva, com pressão negativa no topo, é desprezada:")
    tr = [a for a in x["trechos"] if float(a[1]) > float(a[0])]
    d.tab(["Trecho (m)", "Pressão no topo (kPa)", "Pressão no pé (kPa)", "Empuxo (kN/m)", "Braço até a escavação (m)"], [[f"{num(a[0], 1)} a {num(a[1], 1)}", num(a[2], 1), num(a[3], 1), num(a[4], 1), num(float(a[5]) / float(a[4]) + H - float(a[1]))] for a in tr], "Empuxo ativo por trecho")
    d.eq(rf"V_0 = {t(x['V'], 1)}\ \mathrm{{kN/m}}, \qquad M_0 = {t(x['M'], 1)}\ \mathrm{{kN\cdot m/m}}")
    d.p(f"Passo 3. Abaixo da escavação, a pressão ativa parte de p₀ = {num(x['p0'], 1)} kPa e cresce com o peso submerso γ' = {num(x['sub'])} kN/m³. Momentos em C, com Z = {num(D)}/1,2 = {num(x['z'])} m:")
    Z = x["z"]
    d.eq(rf"M_{{ativo}} = M_0+V_0Z+\frac{{p_0Z^2}}{{2}}+\frac{{K_{{a2}}\gamma'Z^3}}{{6}} = {t(x['M'], 1)}+{t(x['V'] * Z, 1)}+{t(x['p0'] * Z ** 2 / 2, 1)}+{t(x['K2'] * x['sub'] * Z ** 3 / 6, 1)} = {t(x['ativo'], 1)}")
    d.eq(rf"M_{{passivo}} = \frac{{K_{{p2}}\gamma'Z^3}}{{6}} = {t(x['passivo'], 1)}, \qquad FS_{{ficha}} = \frac{{{t(x['passivo'], 1)}}}{{{t(x['ativo'], 1)}}} = {t(x[P])}")
    a_ = (x["Kp"] - x["K2"]) * x["sub"]
    d.p("Passo 4. Cortante nulo e momento máximo:")
    d.eq(rf"z_m = \frac{{p_0+\sqrt{{p_0^2+2aV_0}}}}{{a}} = {t(x['zm'])}\ \mathrm{{m}}, \qquad a = (K_{{p2}}-K_{{a2}})\gamma' = {t(a_, 1)}\ \mathrm{{kN/m^3}}")
    d.eq(rf"M_{{max}} = M_0+V_0z_m+\frac{{p_0z_m^2}}{{2}}-\frac{{a\,z_m^3}}{{6}} = {t(x['Mmax'], 1)}\ \mathrm{{kN\cdot m/m}}")
    mm = float(x["M"] + x["V"] * x["zm"] + x["p0"] * x["zm"] ** 2 / 2 - a_ * x["zm"] ** 3 / 6)
    assert abs(mm / x["Mmax"] - 1) < 1e-9 and abs(a_ * x["zm"] ** 2 / 2 - x["p0"] * x["zm"] - x["V"]) < 1e-6
    d.p(f"Passo 5. Flexão. A estaca com {n} barras de {num(bit, 0)} mm tem momento resistente de cálculo de {num(r['MRd'], 0)} kN·m, por equilíbrio da seção circular, e médio de {num(r['MRm'], 0)} kN·m:")
    d.eq(rf"M_d = 1{{,}}4\times{t(x['Mmax'], 1)}\times{t(r['s'])} = {t(1.4 * r['Mk'], 1)}\ \mathrm{{kN\cdot m}} \leq {t(r['MRd'], 1)}, \qquad FS_{{flex\~{{a}}o}} = \frac{{{t(vs['MR'].media, 0)}}}{{{t(r['Mk'], 1)}}} = {t(x[Q])}")
    d.p("Passo 6. Ponto de projeto da ficha, a combinação mais provável de valores na ruptura:")
    d.tab(["Variável", "Média", "Valor na ruptura", "Razão", "Peso α² (%)"], [[ROT[p.nome], num(p.nominal, 2), num(p.projeto, 2), num(p.projeto / p.nominal), num(100 * imp[p.nome], 1)] for p in r["parciais"]], "Ponto de projeto da ficha")
    return d
