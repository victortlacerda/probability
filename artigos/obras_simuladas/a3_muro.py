"""Artigo 3: muro de arrimo de flexão."""
import numpy as np

from . import figuras as F
from .base import *

CURTO = {"Tombamento": "Tombamento", "Deslizamento": "Deslizamento", "Capacidade de carga da base": "Base"}
ROT = {"phi1": "Atrito do aterro φ'₁", "c2": "Coesão da base c'₂", "phi2": "Atrito da base φ'₂", "gama1": "Peso do aterro γ₁", "q": "Sobrecarga q"}


def montar(r):
    d_, m, fo, geo, B = r["det"], r["modos"], r["form"], r["geo"], r["B"]
    T, S, K = m
    v, cens = r["varredura"], {x.nome: x.saidas for x in r["cenarios"]}
    a2, a3 = cens["Drenagem obstruída (água a 2 m)"], cens["Drenagem obstruída (água a 3,5 m)"]
    base = cens["Caso base"]
    fc = fo[S]
    assert r["critico"] == S and fo[T].beta > 8 and fo[K].beta > 7 and a3[S].fs_medios < 1
    ad = {a: x["raiz"].adotado for a, x in v["alvos"].items()}
    k = r["custo"]["casos"]
    d = Artigo("Confiabilidade de um muro de arrimo: três verificações atendidas, três riscos diferentes", "Estudo com obra simulada",
               "Reliability of a cantilever retaining wall: three checks satisfied, three different risks",
               f"Este artigo avalia um muro de arrimo de flexão simulado, com 5 m de altura, que atende aos fatores de segurança (FS) mínimos de tombamento, deslizamento e capacidade de carga da base. Os riscos das três verificações são muito diferentes: o índice de confiabilidade (β) é {num(fo[T].beta, 1)} no tombamento, {num(fo[K].beta, 1)} na base e {num(fc.beta, 1)} no deslizamento, que responde por praticamente toda a probabilidade de falha (pf) do muro, de {pct(fc.pf)}. "
               f"A drenagem é decisiva: com 2 m de água atrás do muro, a pf sobe para {pct(a2[S].pf)}, e com 3,5 m o FS médio fica abaixo de 1. Uma base de {num(B)} m atende a β de 3,09.",
               f"This paper assesses a simulated 5 m high cantilever retaining wall that satisfies the minimum factors of safety (FS) for overturning, sliding and bearing capacity. The risks behind the three checks are very different: the reliability index is {fo[T].beta:.1f} for overturning, {fo[K].beta:.1f} for bearing and {fc.beta:.1f} for sliding, which accounts for practically the whole probability of failure of the wall, {100 * fc.pf:.2f}%. "
               f"Drainage is decisive: with 2 m of water behind the wall the probability of failure rises to {100 * a2[S].pf:.1f}%, and with 3.5 m the mean FS falls below 1. A {B:.2f} m wide base meets a reliability index of 3.09.",
               ["muro de arrimo", "confiabilidade", "deslizamento", "drenagem", "sistema em série"], ["retaining wall", "reliability", "sliding", "drainage", "series system"], ("rankine", "vesic", "nbr11682", "ditlevsen"))
    d.h(1, "Introdução")
    d.ps("A verificação externa de um muro de arrimo pede fatores de segurança (FS) diferentes para tombamento, deslizamento e capacidade de carga da base. Quando os três são atendidos, o muro é aceito. Os mínimos, porém, vieram da experiência e não garantem riscos parecidos.",
         "Este artigo mede esses riscos em uma obra simulada e responde a três perguntas. Qual verificação controla a probabilidade de falha (pf) do muro? Quanto a falha da drenagem muda o quadro? Que largura de base atende a um risco escolhido?",
         "**A obra é fictícia.** Geometria, ensaios e custos foram criados para mostrar o método, e os resultados não valem como parâmetro para outra obra.")
    d.h(1, "A obra simulada")
    d.p(f"O muro de concreto armado contém um aterro compactado de 5 m, com sobrecarga média de 10 kPa. A base tem 0,50 m de espessura e ponta de {num(geo['bp'])} m; o fuste varia de {num(geo['bt'])} m no topo a {num(geo['bb'])} m no pé (Figura 1a). O embutimento é de 1 m, e o empuxo passivo na frente foi desprezado. O sistema de drenagem mantém o aterro seco no projeto.")
    d.img(F.obra_muro(r), "Seção do muro e resultado das três verificações")
    lab = r["lab"]
    d.p(f"A investigação simulada tem 12 ensaios no aterro e no solo de fundação. Eles deram atrito médio de {num(lab['phi1']['media'], 1)}° no aterro e, na fundação, coesão de {num(lab['c2']['media'], 1)} kPa e atrito de {num(lab['phi2']['media'], 1)}°. As distribuições ajustadas aparecem na Figura 2.")
    d.img(F.ensaios(lab, (("phi1", "Atrito do aterro φ'₁ (°)"), ("c2", "Coesão da fundação c'₂ (kPa)"))), "Ensaios simulados e distribuições ajustadas")
    tab_variaveis(d, r["vs"], {"phi1": (ROT["phi1"] + " (°)", 1, "Ensaios simulados"), "c2": (ROT["c2"] + " (kPa)", 1, "Ensaios simulados"), "phi2": (ROT["phi2"] + " (°)", 1, "Ensaios simulados"), "gama1": (ROT["gama1"] + " (kN/m³)", 1, "Hipótese"), "q": (ROT["q"] + " (kPa)", 0, "Hipótese")},
                  "Variáveis do muro", "CV é o coeficiente de variação, isto é, o desvio padrão dividido pela média. Correlação adotada entre c'₂ e φ'₂: −0,50.")
    d.h(1, "Método")
    termos(d, ("FS", "pf", "beta", "CV", "alfa", "PP", "FOSM", "PEM", "FORM", "MC", "RSM"))
    d.p("Os empuxos são os de Rankine (1857), e a capacidade de carga da base segue Vesić (1973), com carga excêntrica e inclinada. As três verificações são:")
    d.eq(r"FS_{tomb} = \frac{M_e}{M_t}, \qquad FS_{desl} = \frac{N\,\tan\left(\frac{2}{3}\phi'_2\right)+\frac{1}{2}\,c'_2\,B}{E_h}, \qquad FS_{base} = \frac{q_u\,B'}{V}")
    metodo_comum(d, r"g_i = FS_i - 1, \qquad g = \min(g_1,\ g_2,\ g_3)")
    d.p("O muro falha se qualquer verificação falhar, o que forma um sistema em série. A pf do conjunto foi limitada pelos limites de Ditlevsen (1979), que usam a correlação entre os modos.")
    ferramentas(d, [["0 e 1", "Ajuste de distribuições, métodos de confiabilidade e sistemas", "Ensaios, β de cada verificação e pf do conjunto"], ["3", "Fator de segurança probabilístico em estacas (Aoki)", "Não se aplica; ver o artigo de estacas"], ["4", "Monte Carlo de cenários", "Drenagem, sobrecarga, compactação e escavação na frente"],
                    ["5", "Comparador de métodos e fatores parciais", "Conjunto e deslizamento"], ["7", "Projeto inverso e custo × risco", "Largura da base para cada β"], ["10", "Superfície de resposta", "Uma superfície por verificação"]])
    d.h(1, "Resultados")
    d.h(2, "Projeto convencional e confiabilidade")
    d.p(f"A base foi alargada de 10 em 10 cm até atender aos três mínimos, o que levou a B de {num(B)} m. Quem definiu a largura foi o deslizamento.")
    d.tab(["Verificação", "FS mínimo", "FS médio", "β", "pf"], [[s, num(r["mins"][s], 1), num(d_[s]), num(fo[s].beta), pct(fo[s].pf)] for s in m], "Três verificações do muro projetado", larguras=[5, 2, 2, 1.6, 4])
    d.p(f"O tombamento tem FS {num(float(d_[T]) / r['mins'][T], 1)} vezes maior que o mínimo e pf desprezível. O deslizamento atende por pouco e concentra o risco. A soma das três probabilidades é igual à do deslizamento até a terceira casa, e os limites de Ditlevsen (1979) para o conjunto coincidem em {pct(r['sistema']['ditlevsen'][0])}. A simulação das três verificações juntas deu {pct(base['Conjunto (qualquer verificação)'].pf)}.")
    d.p("Valores de β acima de 6 não devem ser lidos como probabilidades reais. Eles indicam que a falha, se vier, virá de outra causa, como erro de projeto ou de execução.")
    imp = fc.importancia
    o = sorted(imp, key=imp.get, reverse=True)
    d.img(F.painel(F.barras([ROT[q] for q in o], [100 * imp[q] for q in o], "Parcela da incerteza (%)", "Peso no ponto de projeto", 0), F.tornado(base[S], ROT)), "Peso de cada variável no deslizamento")
    d.p(f"No deslizamento, a sobrecarga pesa {pct(imp['q'])}, o atrito do aterro, {pct(imp['phi1'])}, e o da base, {pct(imp['phi2'])}. A coesão e o peso do aterro quase não contam no ponto de projeto. Limitar a sobrecarga no topo é, portanto, uma medida de segurança tão importante quanto ensaiar o solo." if o[0] == "q" else
        f"No deslizamento, as parcelas são: " + "; ".join(f"{ROT[q].lower()}, {pct(imp[q])}" for q in o) + ".")
    d.h(2, "Comparação dos métodos de confiabilidade")
    tab_metodos(d, r["comp"], "Quatro métodos para o conjunto das verificações", "o FORM do conjunto usa o ponto de projeto da verificação crítica.")
    q = {x.nome: x for x in r["formas"]}
    d.p(f"O FORM ficou a {num(abs(r['comp'].linhas[2].erro_beta))} da simulação, enquanto FOSM e PEM erraram cerca de {num(abs(r['comp'].linhas[0].erro_beta), 1)}. No deslizamento, o FOSM dá β de {num(q['FS - 1'].fosm)} escrevendo a falha como FS − 1 e {num(q['R - S (kN/m)'].fosm)} escrevendo como resistência menos solicitação. O FORM dá {num(q['FS - 1'].form)} nas duas formas.")
    par = {p.nome: p for p in r["parciais"]}
    d.p(f"No ponto de projeto do deslizamento, o atrito do aterro é {num(par['phi1'].projeto, 1)}°, o da fundação, {num(par['phi2'].projeto, 1)}°, a coesão, {num(par['c2'].projeto, 1)} kPa e a sobrecarga, {num(par['q'].projeto, 1)} kPa, {num(100 * (par['q'].fator - 1), 0)}% acima da média.")
    d.h(2, "Cenários")
    d.tab(["Cenário", "FS tombamento", "FS deslizamento", "FS base", "β do conjunto", "pf do conjunto"], [[n_, num(s[T].fs_medios), num(s[S].fs_medios), num(s[K].fs_medios), num(s["Conjunto (qualquer verificação)"].beta), pct(s["Conjunto (qualquer verificação)"].pf)] for n_, s in cens.items()], "Muro em seis cenários", "FS com todas as variáveis na média; altura da água medida a partir do fundo da base.", larguras=[5, 2, 2.1, 1.4, 1.8, 2])
    cj = "Conjunto (qualquer verificação)"
    d.img(F.painel(F.histograma(r["cenarios"], S, ["Caso base", "Drenagem obstruída (água a 2 m)"], 2.6), F.barras(["Caso base", "Água a 2 m", "Água a 3,5 m", "Sobrecarga\nem dobro", "Aterro mal\ncompactado", "Escavação\nna frente"], [s[cj].beta for s in cens.values()], "Índice de confiabilidade (β)", "Conjunto", marcas=(2.33, 3.09))), "Efeito dos cenários no muro")
    d.p(f"Com 2 m de água, a pf passa de {pct(base[cj].pf)} para {pct(a2[cj].pf)}, mais de {num(a2[cj].pf / base[cj].pf // 10 * 10, 0)} vezes maior. Com 3,5 m, o FS médio de deslizamento é {num(a3[S].fs_medios)} e a ruptura é o resultado esperado. O tombamento ainda teria FS de {num(a3[T].fs_medios)}. "
        f"Sobrecarga em dobro leva a pf a {pct(cens['Sobrecarga em dobro'][cj].pf)}, e aterro mal compactado, a {pct(cens['Aterro mal compactado'][cj].pf)}. A escavação na frente não muda o deslizamento porque o empuxo passivo já não entrava na conta.")
    d.h(2, "Projeto inverso e custo do risco")
    tab_inverso(d, v, "Largura da base B (m)", 2, "Largura da base para cada β exigido, no conjunto das verificações")
    d.img(F.painel(F.curva_beta([(CURTO[s], v["x"], v["modos"][s]) for s in (S, K, T)], (2.33, 3.09, 3.8), "Largura da base B (m)", teto=12, adotados=[(B, fc.beta, "projeto")]), F.curva_custo(v, r["custo"], "Largura da base B (m)", "mil reais por metro")), "Confiabilidade e custo esperado em função da largura da base")
    d.p(f"Cada 10 cm de base aumentam β em cerca de {num((v['beta'][list(v['x']).index(B) + 1] - fc.beta))} perto da solução. Com preços hipotéticos de R$ 1.900 por metro cúbico de concreto armado e R$ 60 por metro cúbico de escavação e reaterro, a largura de menor custo esperado é {num(k[0]['x'])} m para falha de {reais(k[0]['cf'])} por metro, {num(k[1]['x'])} m para {reais(k[1]['cf'])} e {num(k[2]['x'])} m para {reais(k[2]['cf'])}. A base de projeto coincide com o caso intermediário.")
    rs = r["rsm"]
    d.p(f"A superfície de resposta, com um polinômio por verificação, deu β de {num(rs[S]['beta'])} no deslizamento com {rs[S]['aval']} cálculos, contra {num(rs[S]['beta_direto'])} do cálculo direto. Nas outras duas, a diferença foi menor que {num(max(abs(rs[s]['beta'] - rs[s]['beta_direto']) for s in (T, K)) + .005, 2)}, mesmo com pontos de projeto muito distantes das médias.")
    d.h(1, "Discussão e limites")
    d.ps("O estudo não inclui erro do método de cálculo, por falta de medições que o calibrem. A pf do deslizamento está, portanto, subestimada. O mesmo vale para o coeficiente de 2/3 no atrito e de 1/2 na coesão entre base e solo, tratados como fixos.",
         "A estabilidade global, que pode governar muros sobre solo fraco, o dimensionamento do concreto e os deslocamentos não foram verificados. Para a estabilidade global, a NBR 11682 (ABNT, 2009) e os mínimos adotados aqui devem ser conferidos na edição vigente.",
         "Os cenários de água supõem nível parado e pressão hidrostática, inclusive a subpressão na base. É uma situação severa, adequada para mostrar a consequência de um dreno entupido, mas não diz com que frequência isso ocorre.")
    d.h(1, "Conclusão")
    d.ps(f"O muro atende aos três FS mínimos, e o risco está quase todo no deslizamento. Os mínimos usuais não equilibram as verificações: FS de {num(d_[S])} no deslizamento dá β de {num(fc.beta, 1)}, e FS de {num(d_[T])} no tombamento dá {num(fo[T].beta, 1)}.",
         f"A segurança depende mais da drenagem que de alguns centímetros de base. Dois metros de água multiplicam a pf por mais de {num(a2[cj].pf / base[cj].pf // 10 * 10, 0)}. Drenos com inspeção e manutenção e o controle da sobrecarga no topo são parte da segurança do muro.",
         f"Pelo projeto inverso, {num(ad[2.33])} m de base atendem a β de 2,33, {num(ad[3.09])} m a 3,09 e {num(ad[3.8])} m a 3,80.")
    x, vs = d_, r["vs"]
    P, E = x["P"], x["E"]
    d.apendice("Memória de cálculo do muro")
    d.p("Passo 1. Coeficiente de empuxo ativo de Rankine e empuxos por metro de muro:")
    d.eq(rf"K_a = \tan^2\left(45^\circ-\frac{{{t(vs['phi1'].media, 1)}^\circ}}{{2}}\right) = {t(x['Ka'], 3)}")
    e1, e2 = float(E["solo acima da água"][0]), float(E["sobrecarga"][0])
    d.eq(rf"E_\gamma = \frac{{1}}{{2}}K_a\gamma_1H^2 = {t(e1, 1)}\ \mathrm{{kN/m}}, \qquad E_q = K_a\,q\,H = {t(e2, 1)}\ \mathrm{{kN/m}}, \qquad E_h = {t(x['Eh'], 1)}\ \mathrm{{kN/m}}")
    d.p("Passo 2. Pesos e braços em relação à ponta da base:")
    d.tab(["Parcela", "Peso (kN/m)", "Braço (m)", "Momento (kN·m/m)"], [[n_.capitalize(), num(p, 1), num(a), num(float(p) * float(a), 1)] for n_, (p, a) in P.items()] + [["**Soma**", f"**{num(x['W'], 1)}**", "", f"**{num(x['Me'], 1)}**"]], "Pesos e momentos estabilizantes", "a sobrecarga sobre o talão não entra nos momentos estabilizantes.", larguras=[5, 2.4, 2, 3])
    d.p("Passo 3. Tombamento:")
    d.eq(rf"M_t = {t(e1, 1)}\times\frac{{5}}{{3}}+{t(e2, 1)}\times\frac{{5}}{{2}} = {t(x['Mt'], 1)}\ \mathrm{{kN\cdot m/m}}, \qquad FS = \frac{{{t(x['Me'], 1)}}}{{{t(x['Mt'], 1)}}} = {t(x[T])}")
    d.p(f"Passo 4. Deslizamento, com dois terços do atrito e metade da coesão no contato da base:")
    d.eq(rf"T = {t(x['N'], 1)}\times\tan({t(2 * vs['phi2'].media / 3, 1)}^\circ)+0{{,}}5\times{t(vs['c2'].media, 1)}\times{t(B)} = {t(x['T'], 1)}\ \mathrm{{kN/m}}, \qquad FS = \frac{{{t(x['T'], 1)}}}{{{t(x['Eh'], 1)}}} = {t(x[S])}")
    d.p(f"Passo 5. Capacidade de carga, com a carga vertical V de {num(x['V'], 1)} kN/m, que inclui a sobrecarga sobre o talão, e os fatores de inclinação. A excentricidade de {num(x['e'], 3)} m reduz a largura efetiva B' a {num(x['Bef'])} m:")
    d.eq(rf"q_u = c'_2N_ci_c+q_0N_qi_q+\frac{{1}}{{2}}\gamma_2B'N_\gamma i_\gamma = {t(vs['c2'].media, 1)}\times{t(x['Nc'], 1)}\times{t(x['ic'])}+{t(x['q0'], 0)}\times{t(x['Nq'], 1)}\times{t(x['iq'])}+0{{,}}5\times18\times{t(x['Bef'])}\times{t(x['Ng'], 1)}\times{t(x['ig'])}")
    d.eq(rf"q_u = {t(x['qu'], 1)}\ \mathrm{{kPa}}, \qquad FS = \frac{{{t(x['qu'], 1)}\times{t(x['Bef'])}}}{{{t(x['V'], 1)}}} = {t(x[K])}")
    qu = vs["c2"].media * x["Nc"] * x["ic"] + 18 * x["Nq"] * x["iq"] + 9 * x["Bef"] * x["Ng"] * x["ig"]
    Tt = x["N"] * np.tan(np.radians(2 * vs["phi2"].media / 3)) + .5 * vs["c2"].media * B
    assert abs(qu / x["qu"] - 1) < 1e-6 and abs(Tt / x["T"] - 1) < 1e-6, (qu, x["qu"], Tt, x["T"])
    assert abs(sum(float(p) * float(a) for p, a in P.values()) / x["Me"] - 1) < 1e-9
    d.p("Passo 6. Ponto de projeto do deslizamento, a combinação mais provável de valores na ruptura:")
    d.tab(["Variável", "Média", "Valor na ruptura", "Razão", "Peso α² (%)"], [[ROT[p.nome], num(p.nominal, 1), num(p.projeto, 1), num(p.projeto / p.nominal), num(100 * imp[p.nome], 1)] for p in r["parciais"]], "Ponto de projeto do deslizamento")
    return d
