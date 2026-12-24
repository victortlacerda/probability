"""Artigo 1: edifício sobre sapatas."""
from .base import *
from . import figuras as F


def montar(r):
    g, c = r["grupos"], r["grupos"]["Centro"]
    f, sis, v = c["form"], r["sistema"], r["varredura"]
    cen = {x.nome: x.saidas["Capacidade de carga"] for x in r["cenarios"]}
    imp = f.importancia
    placa = cen["Com provas de carga em placa"]
    esc, agua = cen["Escavação ao lado"], cen["Nível d'água na superfície"]
    rs = r["rsm"]
    adot = {a: x["raiz"].adotado for a, x in v["alvos"].items()}
    # afirmações que o texto faz; se os números mudarem, a geração para aqui
    assert imp["M"] > .6 and placa.beta > 4 and esc.beta < agua.beta < f.beta and sis["proprio"] > sis["comum"]
    assert rs["pf_mc"] > 5 * f.pf
    d = Artigo("Confiabilidade das sapatas de um edifício: o erro do método pesa mais que o solo", "Estudo com obra simulada",
               "Reliability of the spread footings of a building: model error outweighs soil variability",
               f"Este artigo aplica análise de confiabilidade às 12 sapatas de um edifício simulado de quatro pavimentos. As sapatas foram dimensionadas do modo usual, com fator de segurança (FS) de pelo menos 3, e depois avaliadas com as incertezas do solo, das cargas e do método de cálculo. "
               f"A sapata mais crítica tem FS de {num(c['FS'])}, índice de confiabilidade (β) de {num(f.beta)} e probabilidade de falha (pf) de {pct(f.pf)}. O erro do método de capacidade de carga responde por {pct(imp['M'])} da incerteza, e o ângulo de atrito, por {pct(imp['phi'])}. "
               f"Provas de carga em placa que reduzissem esse erro à metade levariam β a {num(placa.beta)}. Uma escavação vizinha, ao contrário, elevaria a pf a {pct(esc.pf)}. Para o edifício inteiro, a pf fica entre {pct(sis['comum'])} e {pct(sis['proprio'])}.",
               f"This paper applies reliability analysis to the 12 spread footings of a simulated four-storey building. The footings were sized in the usual way, with a factor of safety (FS) of at least 3, and then assessed with uncertain soil, loads and calculation method. "
               f"The most critical footing has FS = {c['FS']:.2f}, reliability index = {f.beta:.2f} and probability of failure = {100 * f.pf:.2f}%. Model error accounts for {100 * imp['M']:.0f}% of the uncertainty and the friction angle for {100 * imp['phi']:.0f}%. "
               f"Plate load tests that halved the model error would raise the index to {placa.beta:.2f}, whereas a nearby excavation would raise the probability of failure to {100 * esc.pf:.1f}%. For the whole building it lies between {100 * sis['comum']:.2f}% and {100 * sis['proprio']:.2f}%.",
               ["sapatas", "confiabilidade", "capacidade de carga", "erro de modelo", "projeto inverso"], ["spread footings", "reliability", "bearing capacity", "model error", "inverse design"],
               ("vesic", "terzaghi", "meyerhof", "nbr6122"))
    d.h(1, "Introdução")
    d.ps("O projeto de sapatas costuma adotar fator de segurança (FS) global de 3 e tratar o resultado como seguro. Esse número não diz qual é a chance de ruptura nem de onde ela vem. Duas sapatas com o mesmo FS podem ter riscos diferentes, e o dinheiro da investigação pode ir para o ensaio que menos ajuda.",
         "Este artigo responde a três perguntas em uma obra simulada. Qual é a probabilidade de falha (pf) de sapatas projetadas com FS 3? Qual incerteza a controla? Qual largura atende a um risco escolhido, e a que custo?",
         "**A obra é fictícia.** Terreno, ensaios, cargas e custos foram gerados por computador para mostrar o método, e os resultados não valem como parâmetro para outra obra.")
    d.h(1, "A obra simulada")
    d.p(f"O edifício tem 12 pilares em malha de 5 m por 5 m, com quatro sapatas de canto, seis de borda e duas centrais (Figura 1). O terreno é um silte arenoso com nível d'água (NA) a 5 m. As sapatas são quadradas, assentadas a 1,5 m. As cargas características são de {num(g['Canto']['G'] + g['Canto']['Q'], 0)} kN no canto, {num(g['Borda']['G'] + g['Borda']['Q'], 0)} kN na borda e {num(c['G'] + c['Q'], 0)} kN no centro, 80% delas permanentes.")
    d.img(F.obra_sapatas(r), "Planta das sapatas e corte na sapata central")
    lab = r["lab"]
    d.p(f"A investigação simulada tem 14 ensaios de resistência, sorteados de um terreno com médias de 9 kPa de coesão e 25° de atrito. Os ensaios deram médias de {num(lab['c']['media'], 1)} kPa e {num(lab['phi']['media'], 1)}°, com correlação de {num(lab['rho'])} entre as duas (Figura 2). O projetista só conhece os valores dos ensaios, e é com eles que o cálculo segue. "
        f"As distribuições normal e lognormal passaram no teste de Anderson-Darling em todos os casos. Para a coesão e o atrito foi adotada a lognormal, que não admite valor negativo.")
    d.img(F.ensaios(lab, (("c", "Coesão efetiva c' (kPa)"), ("phi", "Ângulo de atrito φ' (°)"))), "Ensaios simulados e distribuições ajustadas")
    vs = r["problema"].variaveis
    tab_variaveis(d, vs, {"c": ("Coesão efetiva c' (kPa)", 1, "Ensaios simulados"), "phi": ("Ângulo de atrito φ' (°)", 1, "Ensaios simulados"), "gama": ("Peso específico γ (kN/m³)", 1, "Ensaios simulados"), "G": ("Carga permanente G (kN)", 0, "Projeto; CV adotado"),
                          "Q": ("Carga variável Q (kN)", 0, "Projeto; CV adotado"), "M": ("Fator de modelo M", 2, "Hipótese, sem calibração")}, "Variáveis da sapata central",
                  "CV é o coeficiente de variação, isto é, o desvio padrão dividido pela média. Correlação adotada entre c' e φ': −0,50.")
    d.p("O fator de modelo M é a razão entre a capacidade de carga medida e a calculada. Sem provas de carga no local, adotou-se média 1 e CV de 0,30. É a hipótese mais importante do estudo e volta à discussão adiante.")
    d.h(1, "Método")
    termos(d, ("FS", "pf", "beta", "CV", "M", "alfa", "FOSM", "PEM", "FORM", "MC", "RSM"))
    d.p("A capacidade de carga segue Vesić (1973), com fatores de forma e de profundidade:")
    d.eq(r"q_u = c'N_c s_c d_c + q_0 N_q s_q d_q + \frac{1}{2}\,\gamma B N_\gamma s_\gamma d_\gamma, \qquad FS = \frac{M\,q_u}{(G+Q)/B^2}")
    metodo_comum(d, r"g = FS - 1")
    ferramentas(d, [["0 e 1", "Ajuste de distribuições, correlação e métodos de confiabilidade", "Ensaios de laboratório e cálculo de β"], ["3", "Fator de segurança probabilístico em estacas (Aoki)", "Não se aplica; ver o artigo de estacas"], ["4", "Monte Carlo de cenários", "Água, carga, escavação vizinha e provas de carga"],
                    ["5", "Comparador de métodos e fatores parciais", "Sapata central"], ["7", "Projeto inverso, custo × risco e sistema", "Largura para cada β, custo esperado e edifício com 12 sapatas"], ["10", "Superfície de resposta", "Teste do polinômio contra o cálculo direto"]])
    d.h(1, "Resultados")
    d.h(2, "Projeto convencional e confiabilidade")
    d.p("A largura de cada sapata foi a menor, em múltiplos de 5 cm, com FS de pelo menos 3 nos valores médios. A Tabela 4 mostra o resultado. O FS quase igual levou a β quase igual, porque as três sapatas estão no mesmo solo.")
    d.tab(["Grupo", "Quantidade", "B (m)", "FS", "β", "pf", "β sem erro do método"], [[k, str(x["n"]), num(x["B"]), num(x["FS"]), num(x["form"].beta), pct(x["form"].pf), num(x["form_sem_M"].beta)] for k, x in g.items()], "Sapatas projetadas com FS mínimo de 3", larguras=[2, 2, 1.6, 1.6, 1.6, 2, 2.6])
    d.p(f"A última coluna mostra o que acontece quando se supõe o método exato: β passa de {num(f.beta)} para {num(c['form_sem_M'].beta)} na sapata central, e a pf cai para {pct(c['form_sem_M'].pf)}. Esse valor é irreal. Uma análise que varia só o solo e as cargas dá segurança falsa.")
    rot = {"c": "Coesão c'", "phi": "Atrito φ'", "gama": "Peso γ", "G": "Carga G", "Q": "Carga Q", "M": "Fator M"}
    o = sorted(imp, key=imp.get, reverse=True)
    d.img(F.painel(F.barras([rot[k] for k in o], [100 * imp[k] for k in o], "Parcela da incerteza (%)", "Peso no ponto de projeto", 0), F.tornado(cen["Caso base"], rot)), "Peso de cada variável na sapata central")
    d.p(f"O fator de modelo concentra {pct(imp['M'])} da incerteza. A coesão quase não aparece no ponto de projeto, embora mova o FS quando varia sozinha (Figura 3b). A explicação é a correlação negativa: quando a coesão cai, o atrito tende a subir e compensa.")
    d.p(f"A escolha da teoria tem efeito parecido. Para a mesma sapata, o FS é {num(r['metodos']['Vesić'])} por Vesić (1973), {num(r['metodos']['Meyerhof'])} por Meyerhof (1963) e {num(r['metodos']['Terzaghi'])} por Terzaghi (1943).")
    d.h(2, "Comparação dos métodos de confiabilidade")
    tab_metodos(d, r["comp"], "Quatro métodos para a sapata central", "erro em β medido contra a simulação.")
    fo = {x.nome: x for x in r["formas"]}
    d.p(f"O FORM ficou a {num(abs(r['comp'].linhas[2].erro_beta))} da simulação. Os dois métodos mais simples erraram β em mais de 1 ponto, porque tratam o FS como se fosse normal. O FOSM ainda depende de como a ruptura é escrita: dá β de {num(fo['FS - 1'].fosm)} com FS − 1 e de {num(fo['ln FS'].fosm)} com o logaritmo do FS, que descrevem a mesma ruptura. O FORM dá {num(fo['FS - 1'].form)} nos dois casos.")
    par = {p.nome: p for p in r["parciais"]}
    d.p(f"O ponto de projeto também fornece fatores parciais para esta sapata. A ruptura mais provável combina M de {num(par['M'].projeto)}, atrito de {num(par['phi'].projeto, 1)}°, carga permanente {num(100 * (par['G'].fator - 1), 0)}% maior e carga variável {num(100 * (par['Q'].fator - 1), 0)}% maior que a média.")
    d.h(2, "Cenários")
    d.tab(["Cenário", "FS médio", "β", "pf"], [[n_, num(s.fs_medios), num(s.beta), pct(s.pf)] for n_, s in cen.items()], "Sapata central em cinco cenários", "FS médio é o fator de segurança com todas as variáveis na média.", larguras=[7, 2, 2, 3])
    d.img(F.painel(F.histograma(r["cenarios"], "Capacidade de carga", ["Caso base", "Escavação ao lado"], 8), F.barras([n_.replace(" (", "\n(").replace("com provas de carga em placa", "") if "(" in n_ else n_.replace("Com provas de carga em placa", "Com provas de\ncarga em placa").replace("Nível d'água na superfície", "Nível d'água\nna superfície").replace("Escavação ao lado", "Escavação\nao lado") for n_ in cen], [s.beta for s in cen.values()], "Índice de confiabilidade (β)", "Resultado", marcas=(2.33, 3.09))),
          "Efeito dos cenários na sapata central")
    d.p(f"A escavação vizinha, que reduz o embutimento de 1,5 m para 0,5 m, é o pior caso: o FS cai para {num(esc.fs_medios)}, ainda acima de 1, mas a pf sobe para {pct(esc.pf)}. A subida da água até a superfície leva a pf a {pct(agua.pf)}. As provas de carga em placa não mudam o FS médio e mesmo assim levam β a {num(placa.beta)}, porque reduzem a maior incerteza.")
    d.h(2, "O edifício como sistema")
    d.p(f"O edifício falha se qualquer sapata romper, o que forma um sistema em série. A simulação de 2 milhões de edifícios deu pf de {pct(sis['comum'])} quando as 12 sapatas compartilham o mesmo solo e de {pct(sis['proprio'])} quando cada uma tem solo próprio. Nos dois casos, o erro do método é comum a todas. "
        f"O limite simples, que supõe falhas independentes, seria de {pct(sis['limites']['independentes'])}. O risco do edifício é, portanto, de {num(sis['comum'] / f.pf, 1)} a {num(sis['proprio'] / f.pf, 1)} vezes o de uma sapata central.")
    d.h(2, "Projeto inverso e custo do risco")
    d.p("Em vez de verificar uma largura, o projeto inverso procura a menor que atinge o β escolhido.")
    tab_inverso(d, v, "Largura B (m)", 2, "Largura da sapata central para cada β exigido")
    d.img(F.painel(F.curva_beta([("Sapata central", v["x"], v["beta"])], (2.33, 3.09, 3.8), "Largura B (m)", adotados=[(r["B"], f.beta, "projeto com FS 3")]), F.curva_custo(v, r["custo"], "Largura B (m)")), "Confiabilidade e custo esperado em função da largura")
    k = r["custo"]["casos"]
    d.p("O custo total esperado soma a construção e a pf multiplicada pelo custo da falha. Os preços são hipotéticos: R$ 1.600 por metro cúbico de concreto armado e R$ 90 por metro cúbico de escavação. " +
        f"Com falha de {reais(k[0]['cf'])}, a largura de menor custo é {num(k[0]['x'])} m. Com {reais(k[1]['cf'])}, é {num(k[1]['x'])} m, e com {reais(k[2]['cf'])}, {num(k[2]['x'])} m. O custo da falha aumentou 25 vezes e a largura ótima mudou só {num(100 * (k[2]['x'] - k[0]['x']), 0)} cm. A decisão é pouco sensível a um valor difícil de estimar.")
    d.h(2, "Superfície de resposta")
    d.p(f"Como teste, o cálculo foi trocado por um polinômio de segundo grau ajustado ao logaritmo do FS. Com {rs['aval']} cálculos em {rs['rodadas']} rodadas, o β sobre a superfície foi {num(rs['beta'])}, contra {num(rs['beta_direto'])} do cálculo direto. A simulação sobre a mesma superfície, porém, deu pf de {pct(rs['pf_mc'])}, cerca de {num(rs['pf_mc'] / f.pf, 0)} vezes a correta. "
        "O polinômio é bom perto do ponto de projeto e ruim longe dele, onde a simulação também sorteia. Com fórmula fechada, o cálculo direto é melhor. A superfície se justifica quando cada análise é cara, como no artigo de taludes desta série.")
    d.h(1, "Discussão e limites")
    d.ps(f"O resultado principal depende do CV de 0,30 adotado para o método. Ele não vem de medição e precisa ser substituído por provas de carga. Isso não enfraquece a conclusão de que o erro do método deve entrar na conta: omiti-lo muda a pf de {pct(f.pf)} para {pct(c['form_sem_M'].pf)}.",
         "O estudo trata só de ruptura do solo. O recalque, que muitas vezes governa o tamanho da sapata, não foi verificado, porque o módulo correspondente ainda não existe no projeto. Também ficaram de fora momentos nos pilares, interação entre sapatas vizinhas e variação do solo dentro de uma mesma sapata. O FS mínimo de 3 deve ser conferido na edição vigente da NBR 6122 (ABNT, 2022) para o caso concreto.",
         f"A curva de β tem um pequeno salto na largura de 1,50 m. Ele vem do fator de profundidade de Vesić (1973), que muda de expressão quando a profundidade passa a ser maior que a largura.")
    d.h(1, "Conclusão")
    d.ps(f"As sapatas projetadas com FS 3 têm pf entre {pct(min(x['form'].pf for x in g.values()))} e {pct(f.pf)}, dentro da faixa usual para fundações. A incerteza que controla esse risco é o erro do método de cálculo, com {pct(imp['M'])} do total.",
         f"Para esta obra, o melhor investimento seria em provas de carga em placa. O cuidado mais importante seria impedir escavações vizinhas sem nova verificação. Uma largura de {num(adot[3.09])} m atende a β de 3,09, igual à do projeto convencional, e {num(adot[3.8])} m atende a 3,80.")
    # memória
    x = c["det"]
    d.apendice("Memória de cálculo da sapata central")
    d.p("Passo 1. Tensão efetiva na cota de apoio, a 1,5 m, com o nível d'água abaixo da zona de ruptura:")
    d.eq(rf"q_0 = \gamma D = {t(vs['gama'].media, 1)} \times {t(1.5, 1)} = {t(x['q0'])}\ \mathrm{{kPa}}")
    d.p(f"Passo 2. Fatores de capacidade de carga para φ' de {num(x['phi'], 1)}°:")
    d.eq(rf"N_q = e^{{\pi\tan\phi'}}\tan^2\left(45^\circ+\frac{{\phi'}}{{2}}\right) = {t(x['Nq'])}, \qquad N_c = \frac{{N_q-1}}{{\tan\phi'}} = {t(x['Nc'])}, \qquad N_\gamma = 2(N_q+1)\tan\phi' = {t(x['Ng'])}")
    d.p("Passo 3. Fatores de forma da sapata quadrada:")
    d.eq(rf"s_c = 1+\frac{{N_q}}{{N_c}} = {t(x['sc'])}, \qquad s_q = 1+\tan\phi' = {t(x['sq'])}, \qquad s_\gamma = {t(x['sg'])}")
    d.p(f"Passo 4. Fatores de profundidade, com k = D/B = 1,5/{num(r['B'])} = {num(1.5 / r['B'], 3)}:")
    d.eq(rf"d_q = 1+2\tan\phi'(1-\sin\phi')^2 k = {t(x['dq'])}, \qquad d_c = d_q-\frac{{1-d_q}}{{N_c\tan\phi'}} = {t(x['dc'])}, \qquad d_\gamma = 1")
    d.p("Passo 5. Capacidade de carga, com as parcelas da coesão, da sobrecarga e do peso do solo:")
    d.eq(rf"q_u = {t(x['pc'], 1)} + {t(x['pq'], 1)} + {t(x['pg'], 1)} = {t(x['qu'], 1)}\ \mathrm{{kPa}}")
    d.p("Passo 6. Tensão aplicada e fator de segurança:")
    d.eq(rf"q = \frac{{{t(c['G'], 0)}+{t(c['Q'], 0)}}}{{{t(r['B'])}^2}} = {t(x['q'], 1)}\ \mathrm{{kPa}}, \qquad FS = \frac{{{t(x['qu'], 1)}}}{{{t(x['q'], 1)}}} = {t(c['FS'])}")
    # conferência independente da memória
    tg = math.tan(math.radians(x["phi"]))
    Nq = math.exp(math.pi * tg) * math.tan(math.radians(45 + x["phi"] / 2)) ** 2
    dq = 1 + 2 * tg * (1 - math.sin(math.radians(x["phi"]))) ** 2 * 1.5 / r["B"]
    Nc = (Nq - 1) / tg
    qu = x["c"] * Nc * (1 + Nq / Nc) * (dq - (1 - dq) / (Nc * tg)) + x["q0"] * Nq * (1 + tg) * dq + .5 * vs["gama"].media * r["B"] * 2 * (Nq + 1) * tg * .6
    assert abs(qu / x["qu"] - 1) < 1e-6, (qu, x["qu"])
    d.p("Passo 7. Ponto de projeto do FORM, isto é, a combinação mais provável de valores na ruptura:")
    d.tab(["Variável", "Média", "Valor na ruptura", "Razão", "Peso α² (%)"], [[rot[p.nome], num(p.nominal, 2), num(p.projeto, 2), num(p.projeto / p.nominal, 2), num(100 * imp[p.nome], 1)] for p in r["parciais"]], "Ponto de projeto da sapata central")
    return d
