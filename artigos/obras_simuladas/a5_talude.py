"""Artigo 5: talude de corte."""
import numpy as np

from . import figuras as F
from .base import *

ROT = {"c": "Coesão c'", "phi": "Atrito φ'", "gama": "Peso γ", "hw": "Nível d'água"}


def montar(r):
    pr = r["prog"]
    sl, p0, pf_ = pr["Slide (Spencer)"], pr["PLAXIS (ψ = 0)"], pr["PLAXIS (ψ = φ')"]
    val = pr["validacao"]
    v, vd = r["varredura"]["Sem drenos"], r["varredura"]["Com drenos"]
    inc, bc, br, bj = v["x"], v["beta"], r["beta_raso"], r["beta_junto"]
    em = lambda i, y: float(y[list(inc).index(i)])
    ad = {a: next(float(i) for i, b in zip(inc, bj) if b >= a) for a in (2.33, 3.09, 3.8)}
    A, N = ad[2.33], v["norma"]
    r["adotada"], r["agua"] = A, ([0, 10 / np.tan(np.radians(40)) + 10, 34], [0, 6, 6])
    cen, dc = r["cenarios"], r["det_cen"]
    base, chuva, dreno, ens, coe = cen.values()
    prob = r["base"]
    k = r["custo"]["Sem drenos"]["casos"]
    kd = r["custo"]["Com drenos"]["casos"]
    raso = r["raso"]
    fa = lambda i: float(v["FS"][list(inc).index(i)])
    assert val["ic"][0] < sl["pf"] < val["ic"][1] and p0["beta"] < pf_["beta"] < sl["beta"] and em(N, br) < 2.33 < em(N, bc)
    assert ens.beta > dreno.beta > base.beta > chuva.beta > coe.beta
    d = Artigo("Confiabilidade de um talude de corte com poucas análises: superfície de resposta com Slide, PLAXIS e Bishop", "Estudo com obra simulada",
               "Reliability of a cut slope with few analyses: response surface with Slide, PLAXIS and Bishop",
               f"Este artigo avalia um talude de corte simulado, com 10 m de altura e inclinação de 40°, e projeta sua correção. A probabilidade de falha (pf) foi calculada pelo método da superfície de resposta (RSM), com {sl['n']} análises por equilíbrio limite no Slide e {p0['n']} por elementos finitos no PLAXIS para cada hipótese de dilatância. "
               f"O índice de confiabilidade (β) da ruptura circular foi de {num(sl['beta'])} no Slide e de {num(p0['beta'])} no PLAXIS com dilatância nula. O abatimento para {num(N, 0)}°, que atende ao fator de segurança (FS) de 1,5, eleva β da ruptura circular para {num(em(N, bc))}, mas deixa a ruptura rasa em {num(em(N, br))}. Para que os dois modos atinjam 2,33, é preciso abater para {num(A, 0)}°. "
               f"Reduzir a incerteza da coesão com mais ensaios aumenta β mais do que instalar drenos.",
               f"This paper assesses a simulated cut slope, 10 m high at 40 degrees, and designs its remediation. The probability of failure was computed with the response surface method, using {sl['n']} limit equilibrium analyses in Slide and {p0['n']} finite element analyses in PLAXIS for each dilatancy assumption. "
               f"The reliability index for circular failure was {sl['beta']:.2f} with Slide and {p0['beta']:.2f} with PLAXIS and zero dilatancy. Flattening the slope to {N:.0f} degrees, which satisfies a factor of safety (FS) of 1.5, raises the index for circular failure to {em(N, bc):.2f} but leaves shallow failure at {em(N, br):.2f}. For both modes to reach 2.33 the slope must be flattened to {A:.0f} degrees. "
               f"Reducing the uncertainty in cohesion through further testing raises the index more than installing drains.",
               ["estabilidade de taludes", "confiabilidade", "superfície de resposta", "elementos finitos", "ruptura rasa"], ["slope stability", "reliability", "response surface", "finite elements", "shallow failure"],
               ("bishop", "spencer", "nbr11682", "ditlevsen"))
    d.h(1, "Introdução")
    d.ps("Uma análise de estabilidade dá o fator de segurança (FS) para um conjunto de parâmetros. A probabilidade de falha (pf) exigiria milhares de análises, o que é inviável com elementos finitos. O método da superfície de resposta (RSM) contorna isso: algumas dezenas de análises bem escolhidas ajustam um polinômio, e as contas de probabilidade são feitas sobre ele.",
         "Este artigo usa o método em uma obra simulada e responde a três perguntas. O talude é seguro? A resposta muda entre equilíbrio limite e elementos finitos? Qual correção reduz mais o risco: abater, drenar ou investigar melhor?",
         "**A obra é fictícia.** Geometria, parâmetros e custos foram escolhidos para mostrar o método. As análises no Slide e no PLAXIS, por outro lado, foram de fato executadas nos dois programas.")
    d.h(1, "A obra simulada")
    d.p(f"O corte tem 10 m de altura e 40° de inclinação, em solo residual homogêneo. O nível d'água (NA) sai do pé e sobe até 6 m acima dele, a 10 m da crista, na mediana. A Figura 1 mostra a seção original e a abatida, resultado deste estudo.")
    d.img(F.obra_talude(r), "Seção do talude original e do abatido")
    e = sl["estudo"]
    tab_variaveis(d, e.variaveis, {"c": (ROT["c"] + " (kPa)", 1, "Hipótese"), "phi": (ROT["phi"] + " (°)", 1, "Hipótese"), "gama": (ROT["gama"] + " (kN/m³)", 1, "Hipótese"), "hw": (ROT["hw"] + " (m)", 1, "Hipótese, entre 0 e 10 m")}, "Variáveis do talude",
                  "CV é o coeficiente de variação, isto é, o desvio padrão dividido pela média. Correlação entre c' e φ': −0,30. Peso saturado 2 kN/m³ acima do natural.")
    d.h(1, "Método")
    termos(d, ("FS", "pf", "beta", "CV", "alfa", "PP", "RSM", "CCD", "FORM", "MC", "IS", "NA"))
    d.p("O planejamento composto central (CCD) escolhe 25 combinações das quatro variáveis: o centro, os 16 vértices e 8 pontos sobre os eixos. Cada combinação é analisada no programa, e os resultados ajustam um polinômio de segundo grau completo:")
    d.eq(r"FS(\mathbf{x}) \approx b_0+\sum_i b_i x_i+\sum_i b_{ii}x_i^2+\sum_{i<j} b_{ij}x_i x_j")
    d.p("O FORM encontra o ponto de projeto no polinômio, um novo planejamento é centrado nele e o ciclo se repete até β mudar menos de 0,05.")
    metodo_comum(d, r"g = FS - 1")
    d.p(f"Três motores calcularam o FS. O Slide usou o método de Spencer (1967) com superfícies circulares. O PLAXIS 2D usou redução de resistência com dois valores de dilatância, ψ = 0 e ψ = φ'. As inclinações e os cenários foram estudados com um programa próprio de Bishop (1955) simplificado, que não depende de licença, com o polinômio ajustado ao logaritmo do FS.")
    ferramentas(d, [["0 e 1", "Distribuições, correlação, métodos de confiabilidade e sistemas", "Variáveis do solo e pf dos dois modos em série"], ["3", "Fator de segurança probabilístico em estacas (Aoki)", "Não se aplica; ver o artigo de estacas"], ["4", "Monte Carlo de cenários e sensibilidade", "Sorteios sobre a superfície e cinco cenários"],
                    ["5", "Comparador de métodos e fatores parciais", "Superfície do Slide"], ["7", "Projeto inverso e custo × risco", "Inclinação para cada β, com e sem drenos"], ["10", "Superfície de resposta com Slide, PLAXIS e Bishop próprio", "Base de todo o estudo"]])
    d.h(1, "Resultados")
    d.h(2, "O talude original em três programas")
    d.tab(["Programa", "Análises", "FS nos valores centrais", "β", "pf"], [[n_, num(x["n"], 0), num(x["fs_mediana"]), num(x["beta"]), pct(x["pf"])] for n_, x in pr.items() if n_ != "validacao"] + [["Bishop próprio", num(prob.n_avaliacoes, 0), num(math.exp(float(prob.estudo.rodadas[0].y[0]))), num(prob.beta), pct(prob.pf)]],
          "Ruptura circular do talude original", "valores centrais são as medianas das variáveis. No Bishop próprio, a pf vem do FORM; nos demais, da simulação sobre a superfície.", larguras=[3.6, 1.8, 3.2, 1.5, 1.8])
    d.p(f"Todos os programas dão FS entre {num(p0['fs_mediana'])} e {num(math.exp(float(prob.estudo.rodadas[0].y[0])))}, acima de 1 e abaixo do mínimo de 1,5. A pf varia de {pct(prob.pf)} a {pct(p0['pf'])}. Uma diferença de {num(100 * (1 - p0['fs_mediana'] / sl['fs_mediana']), 0)}% no FS entre o Slide e o PLAXIS com dilatância nula multiplica a pf por {num(p0['pf'] / sl['pf'], 1)}. Com ψ = φ', o PLAXIS se aproxima do Slide.")
    d.img(F.painel(F.rodadas(pr), F.validacao(val)), "Convergência da superfície de resposta e conferência com análises diretas do Slide")
    d.p(f"O β estabilizou em duas ou três rodadas. Para conferir a superfície do Slide, foram executadas {val['n']} análises diretas, sorteadas por amostragem por importância. A pf direta foi {pct(val['pf'])}, com intervalo de 95% de confiança entre {pct(val['ic'][0])} e {pct(val['ic'][1])}, e a da superfície, {pct(sl['pf'])}. O erro médio quadrático no FS foi de {num(val['rmse'], 3)}.")
    d.p(f"O programa próprio deu FS um pouco maior que o Slide e β {num(prob.beta - sl['beta'])} acima. Ele é usado a seguir para comparar alternativas entre si; o valor absoluto de β deve ser lido com essa folga.")
    imp = sl["imp"]
    o = sorted(imp, key=imp.get, reverse=True)
    d.img(F.painel(F.barras([ROT[q] for q in o], [100 * imp[q] for q in o], "Parcela da incerteza (%)", "Peso no ponto de projeto", 0), F.tornado(r["sens"], ROT)), "Peso de cada variável na ruptura circular, na superfície do Slide")
    d.p(f"O atrito ({pct(imp['phi'])}) e a coesão ({pct(imp['c'])}) concentram a incerteza. O nível d'água pesa só {pct(imp['hw'])} na faixa normal de variação, e a situação muda quando a chuva o eleva de forma sistemática, como mostram os cenários.")
    d.h(2, "Comparação dos métodos de confiabilidade")
    tab_metodos(d, r["comp"], "Quatro métodos sobre a superfície do Slide", "erro em β medido contra a simulação na mesma superfície.")
    q = {y.nome: y for y in r["formas"]}
    d.p(f"Como cada cálculo sobre o polinômio é instantâneo, a simulação é a melhor escolha, e o FORM serve para achar o ponto de projeto. Ele erra {num(abs(r['comp'].linhas[2].erro_beta))} porque a linha de ruptura é curva. O FOSM dá {num(q['FS - 1'].fosm)} ou {num(q['ln FS'].fosm)} conforme a forma da função de falha.")
    par = {p.nome: p for p in r["parciais"]}
    d.p(f"A ruptura mais provável combina coesão de {num(par['c'].projeto, 1)} kPa, atrito de {num(par['phi'].projeto, 1)}° e água a {num(par['hw'].projeto, 1)} m. Em fatores parciais, isso equivale a dividir a coesão média por {num(par['c'].divisor)} e a tangente do atrito por {num(par['phi'].divisor)}.")
    d.h(2, "Cenários")
    d.tab(["Cenário", "FS nas médias", "β", "pf"], [[n_, num(dc[n_]), num(x.beta), pct(x.pf)] for n_, x in cen.items()], "Ruptura circular em cinco cenários, com o programa próprio", larguras=[7, 2, 1.6, 2])
    d.p(f"Chuva prolongada, com água a 8,5 m, triplica a pf, que chega a {pct(chuva.pf)}. Os drenos ganham pouco: a água a 3 m leva β de {num(base.beta)} a {num(dreno.beta)}, porque os círculos críticos deste talude íngreme já passam acima dela. Secar o talude por completo daria o mesmo FS. "
        f"O maior ganho veio de reduzir o CV da coesão de 0,40 para 0,20, que leva β a {num(ens.beta)} sem mudar o FS nem o talude. Esse ganho depende de os ensaios confirmarem a média. Se a coesão real for 30% menor, β cai a {num(coe.beta)}.")
    d.h(2, "Ruptura rasa e sistema")
    d.p(f"A análise até aqui trata de rupturas circulares. Em solo residual, é comum também a ruptura rasa, paralela à superfície, durante chuvas. Ela foi avaliada como talude infinito, com 1,5 m de espessura e metade dela saturada (hipótese). No talude original, o FS é {num(r['raso_det'])}, β é {num(raso.beta)} e a pf é {pct(raso.pf)}. É o modo dominante, com {pct(raso.importancia['c'])} da incerteza na coesão.")
    d.p(f"Os dois modos em série, com correlação de {num(r['R'][0][1])}, têm pf de {pct(r['sistema']['ditlevsen'][0])} pelos limites de Ditlevsen (1979) e de {pct(r['mc_sis'].pf)} por simulação. O talude original não é aceitável, e a causa não apareceria em uma busca restrita a círculos profundos.")
    d.h(2, "Projeto inverso: qual inclinação adotar")
    L = [40, 37, 34, 31, 29, 28, 26, 24]
    d.tab(["Inclinação", "FS circular", "β circular", "β raso", "β dos dois modos"], [[f"{i}°", num(fa(i)), num(em(i, bc)), num(em(i, br)), num(em(i, bj))] for i in L], "Confiabilidade em função da inclinação")
    d.img(F.painel(F.curva_beta([("Circular", inc, bc), ("Raso", inc, br), ("Circular com drenos", vd["x"], vd["beta"])], (2.33, 3.09, 3.8), "Inclinação (°)", adotados=[(A, em(A, br), f"{num(A, 0)}°")], inverte=True),
                   F.curva_custo(v, r["custo"]["Sem drenos"], "Inclinação (°)", "mil reais por metro", inverte=True, teto=4)), "Confiabilidade e custo esperado em função da inclinação")
    d.p(f"O FS circular de 1,5, valor usual da NBR 11682 (ABNT, 2009) para segurança alta, é atingido com {num(N, 0)}°. Nessa inclinação, β circular é {num(em(N, bc))}, mas β da ruptura rasa é só {num(em(N, br))}. Para os dois modos, β de 2,33 pede {num(ad[2.33], 0)}°, 3,09 pede {num(ad[3.09], 0)}° e 3,80, {num(ad[3.8], 0)}°.")
    d.p(f"A solução indicada é abater para {num(A, 0)}°, com {num(r['area'](A), 0)} m³ de corte por metro de talude, e proteger a face com vegetação e drenagem superficial, que atuam justamente no modo raso. Se não houver espaço para o corte, {num(N, 0)}° com proteção superficial calculada é a alternativa, desde que a contribuição da proteção seja verificada.")
    d.p(f"Os custos hipotéticos são R$ 35 por metro cúbico de corte, R$ 25 por metro quadrado de proteção e R$ 900 por metro para drenos. Só para a ruptura circular, o menor custo esperado ocorre a {num(k[0]['x'], 0)}° para falha de {reais(k[0]['cf'])} por metro, a {num(k[1]['x'], 0)}° para {reais(k[1]['cf'])} e a {num(k[2]['x'], 0)}° para {reais(k[2]['cf'])}. "
        f"A opção com drenos custou mais nos três casos ({reais(kd[2]['min'])} contra {reais(k[2]['min'])} no último). A otimização não inclui a ruptura rasa, cujo custo é outro, e por isso não define sozinha a inclinação.")
    d.h(1, "Discussão e limites")
    d.ps(f"A troca de programa mudou β em até {num(sl['beta'] - p0['beta'])}, valor parecido com o ganho de {num(ens.beta - base.beta)} obtido ao reduzir pela metade a incerteza da coesão. Programa, dilatância e qualidade da investigação devem ser declarados junto com a pf.",
         "O solo é homogêneo, e a variação espacial dentro do talude não foi modelada. Isso tende a aumentar a dispersão do FS e a tornar a pf conservadora quando o FS médio é maior que 1. Os erros dos métodos também não foram incluídos. A espessura e a saturação da camada rasa foram fixadas e deveriam ser medidas em um caso real.",
         "A busca do programa próprio e a do Slide consideram só superfícies circulares. O mínimo de 1,5 e as classes de segurança devem ser conferidos na edição vigente da NBR 11682 (ABNT, 2009).")
    d.h(1, "Conclusão")
    d.ps(f"O talude original tem pf de {pct(sl['pf'])} na ruptura circular, pelo Slide, e de {pct(raso.pf)} na ruptura rasa, sob a hipótese de saturação adotada. Precisa de correção.",
         f"Abater até o FS de 1,5 resolve a ruptura circular e não a rasa. A inclinação de {num(A, 0)}° leva os dois modos a β de pelo menos 2,33. Drenos profundos ajudam pouco neste caso, e investigar melhor a coesão rende mais.",
         f"A superfície de resposta permitiu chegar à pf com {sl['n']} análises do Slide e {p0['n']} do PLAXIS por hipótese, e {val['n']} análises independentes confirmaram o resultado do Slide.")
    d.apendice("Memória de cálculo do talude")
    d.p("Passo 1. Ruptura rasa nas médias, com espessura z de 1,5 m, inclinação i de 40° e metade da espessura saturada. Tensão total na vertical e poropressão na superfície de ruptura:")
    z, i = 1.5, math.radians(40)
    sig = 18 * .75 + 20 * .75
    u = 9.81 * .75 * math.cos(i) ** 2
    d.eq(rf"\gamma z = 18\times0{{,}}75+20\times0{{,}}75 = {t(sig, 1)}\ \mathrm{{kPa}}, \qquad u = 9{{,}}81\times0{{,}}75\times\cos^2 40^\circ = {t(u)}\ \mathrm{{kPa}}")
    fs = (8 + (sig * math.cos(i) ** 2 - u) * math.tan(math.radians(30))) / (sig * math.sin(i) * math.cos(i))
    assert abs(fs / r["raso_det"] - 1) < 1e-3, (fs, r["raso_det"])
    d.eq(rf"FS = \frac{{c'+(\gamma z\cos^2 i-u)\tan\phi'}}{{\gamma z\,\sin i\,\cos i}} = \frac{{8+({t(sig * math.cos(i) ** 2)}-{t(u)})\times{t(math.tan(math.radians(30)), 3)}}}{{{t(sig * math.sin(i) * math.cos(i))}}} = {t(fs)}")
    d.p("Passo 2. Ruptura circular pelo método de Bishop simplificado, resolvido por iteração em cada círculo, com busca do menor valor:")
    d.eq(r"FS = \frac{\sum\left[c'b+(W-ub)\tan\phi'\right]/m_\alpha}{\sum W\,\sin\alpha}, \qquad m_\alpha = \cos\alpha+\frac{\sin\alpha\,\tan\phi'}{FS}")
    X, y = e.rodadas[0].X, e.rodadas[0].y
    d.p("Passo 3. Pontos da primeira rodada no Slide e fatores de segurança obtidos. As rodadas seguintes repetem o desenho em torno do ponto de projeto:")
    d.tab(["Ponto", "c' (kPa)", "φ' (°)", "γ (kN/m³)", "Água (m)", "FS"], [[str(j + 1), num(a[0]), num(a[1]), num(a[2]), num(a[3]), num(b, 3)] for j, (a, b) in enumerate(zip(X, y))], "Primeira rodada de análises no Slide", "método de Spencer, superfícies circulares.")
    d.p("Passo 4. Ponto de projeto na superfície final do Slide:")
    d.tab(["Variável", "Média", "Valor na ruptura", "Razão", "Peso α² (%)"], [[ROT[p.nome], num(p.nominal, 1), num(p.projeto), num(p.projeto / p.nominal), num(100 * imp[p.nome], 1)] for p in r["parciais"]], "Ponto de projeto da ruptura circular")
    d.p("Passo 5. Índice de confiabilidade por rodada:")
    d.eq(r"\beta_{Slide} = " + r"\ \rightarrow\ ".join(t(b) for b in e.historico_beta) + r", \qquad \beta_{PLAXIS,\,\psi=0} = " + r"\ \rightarrow\ ".join(t(b) for b in p0["estudo"].historico_beta))
    return d
