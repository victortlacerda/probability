"""Memória de cálculo do projeto inverso e da decisão por custo e risco, no padrão ABNT (Fase 7)."""
from __future__ import annotations

from datetime import date

import numpy as np

from geotecnia.estaqueamento import FS_XI, xi
from relatorio import Documento

from . import inverso as I
from . import siglas
from .memoria import METODO_REF, REFS, t
from ..comum.formato import fpf, num

NOMES = {"solo": "Variação do solo (V)", "resistencia": "Viés do método (M)", "permanente": "Carga permanente (G), kN", "variavel": "Carga variável (Q), kN"}
SIGLAS = [("HL-RF", "algoritmo de Hasofer-Lind-Rackwitz-Fiessler", "sequência de aproximações por reta que leva ao ponto de projeto do FORM")]
SIMBOLOS = [("Cf", "custo da falha", "reforço, atraso e dano, em reais por estaca"), ("C0", "custo inicial", "estaca, bloco e mobilização, em reais por estaca"),
            ("E[C]", "custo total esperado", "custo inicial mais probabilidade de falha (pf) vezes custo da falha"),
            ("V", "variação do solo", "fator de média 1 que representa a diferença de resistência entre pontos do terreno"),
            ("α²", "importância", "parcela da incerteza devida a cada variável; a soma dá 1")]


def montar(v: I.Inverso) -> Documento:
    c, p, tr = v.c, v.c.p, v.todo
    op, est = c.res.opcoes, c.res.opcoes.estaca
    nome, Nome, un, k = v.rotulo
    comp = v.p["variavel"] == "comprimento"
    ac, custo, hoje = tr.acoes, v.custos, date.today()
    alvo_ok = tr.alvo.adotado is not None
    q = tr.em(tr.alvo.adotado) or tr.pontos[-1]
    x, f = q["x"], q["form"]
    normal = v.p["distribuicao"] == "normal"
    doc = Documento(p["obra"] or "Estaqueamento", "Memória de cálculo do projeto inverso por confiabilidade", {
        "empresa": p["empresa"], "autor": p["autor"], "local": p["local"], "ano": str(hoje.year),
        "natureza": f"Relatório técnico com memória de cálculo do {nome} de estacas pelo índice de confiabilidade alvo e pelo custo total esperado"
                    + (". Dados fictícios, só para demonstração." if p["ficticio"] else ".")})
    doc.siglas = sorted(siglas.SIGLAS + SIGLAS, key=lambda s: s[0].lower())
    doc.simbolos = siglas.SIMBOLOS + SIMBOLOS
    usadas = {"nbr", "barros", "zhang", {"Aoki-Velloso": "aoki75", "Décourt-Quaresma": "decourt", "Teixeira": "teixeira"}[op.metodo]}
    usadas |= {ch for ch, s in (("whitman", "Whitman"), ("en", "EN 1990")) if s in v.alvo_nome} | {ch for ch, s in (("dantas", "Dantas"), ("geo135", "Geotecnia n.º 135")) if s in c.vies_fonte}
    doc.refs = [REFS[u] for u in usadas] + [
        "ANG, A. H-S.; TANG, W. H. **Probability concepts in engineering**: emphasis on applications to civil and environmental engineering. 2. ed. Hoboken: Wiley, 2007.",
        "HASOFER, A. M.; LIND, N. C. Exact and invariant second-moment code format. **Journal of the Engineering Mechanics Division**, New York, v. 100, n. EM1, p. 111-121, 1974."]
    doc.resumo = (("Os dados deste relatório são fictícios e servem só para demonstração. " if p["ficticio"] else "")
                  + f"Este relatório inverte o problema usual de fundações: parte do índice de confiabilidade (β) desejado e calcula o {nome} da estaca. " + " ".join(v.conclusao))
    doc.palavras = ["fundações", "estacas", "confiabilidade", "projeto inverso", "custo esperado"]

    doc.h(1, "Introdução")
    doc.p(f"O cálculo usual verifica o fator de segurança (FS) de uma estaca já definida. Este relatório responde a duas perguntas de projeto: qual {nome} atinge o índice de confiabilidade (β) alvo "
          f"e qual {nome} tem o menor custo total, incluindo o risco.")
    if p["ficticio"]:
        doc.p("**Os dados são fictícios e servem só para demonstração. Não usar em projeto.**")
    doc.p("O resultado é comparado com o critério do fator de segurança (FS) global da NBR 6122 (ABNT, 2022), que continua obrigatório.")

    doc.h(1, "Conceitos usados no cálculo")
    doc.p("**Índice de confiabilidade (β).** É a distância entre o projeto e a falha, contada em desvios padrão. Quanto maior, mais seguro.")
    doc.p("**Probabilidade de falha (pf).** É a chance de a solicitação superar a resistência.")
    doc.p("**Método de confiabilidade de primeira ordem (FORM).** Procura o ponto de projeto, que é a combinação mais provável de resistência baixa e carga alta que leva à falha (Hasofer; Lind, 1974). "
          "A distância até esse ponto é o índice de confiabilidade (β).")
    doc.p("**Risco.** É a probabilidade de falha (pf) multiplicada pelo custo da falha. Expressa em reais o que se espera perder, em média, por estaca.")

    doc.h(1, "Dados de entrada")
    lin = [["Tipo de estaca", est.tipo], ["Diâmetro ou lado", f"{num(est.dimensao)} m" if comp else "variável do problema"],
           ["Comprimento", "variável do problema" if comp else f"{num(op.comprimento, 1)} m"], ["Método de previsão da resistência", METODO_REF[op.metodo]],
           ["Sondagens", ", ".join(s.nome for s in c.furos)], ["Distribuição das variáveis", v.p["distribuicao"]],
           ["Viés do método (M)", f"média {num(op.vies_media)} e coeficiente de variação (CV) {num(op.vies_cv)}. {c.vies_fonte}"],
           ["Faixa de busca", f"{num(tr.pontos[0]['x'], k)} a {num(tr.pontos[-1]['x'], k)} {un}"]]
    doc.tab(["Item", "Valor adotado"], lin, "Dados gerais do cálculo", larguras=[6, 10])
    doc.tab(["Item", "Valor (R$)"], [[n, num(v.p[ch], 0)] for ch, n in I.CUSTOS.items()], "Custos informados", "Reforço, atraso e dano compõem o custo da falha de uma estaca. A mobilização é o total da obra."
            + (" Valores de exemplo, não preços de mercado." if v.p["custos_exemplo"] else ""), fonte="dados do usuário", larguras=[10, 6])

    doc.h(1, "Memória de cálculo")
    doc.h(2, "Passo 1: alvo de confiabilidade")
    doc.p(f"O índice de confiabilidade (β) alvo é {num(v.beta_alvo)} ({v.alvo_nome}). A probabilidade de falha (pf) equivalente é:")
    from scipy.stats import norm
    pfa = float(norm.sf(v.beta_alvo))
    doc.eq(rf"p_{{f,alvo}} = \Phi(-\beta_{{alvo}}) = \Phi(-{t(v.beta_alvo)}) = {t(100 * pfa, 3)}\%")
    doc.h(2, "Passo 2: carga na estaca de referência")
    doc.p(("A estaca de referência é a mais carregada do projeto." if v.p["carga"] == "maior" else "A estaca de referência recebe a carga média do projeto.") + " G é a carga permanente e Q é a variável:")
    doc.eq(rf"S = G + Q = {t(ac.G, 1)} + {t(ac.Q, 1)} = {t(ac.S, 1)}\ \mathrm{{kN}}")
    doc.p(f"Os coeficientes de variação (CV) são {num(ac.cv_g)} para a carga permanente e {num(ac.cv_q)} para a variável.")
    doc.h(2, "Passo 3: resistência em função da geometria")
    doc.p(f"Para cada {nome}, a resistência é calculada em todas as sondagens pelo método de {METODO_REF[op.metodo]}"
          + (", com a ponta na cota de projeto, 1 m acima e 1 m abaixo (Barros et al., 2010)" if op.tres_valores else "") + f". A tabela mostra o {nome} de {num(x, k)} {un}"
          + ("" if alvo_ok else ", o maior da faixa, porque nenhum atinge o alvo") + ".")
    m = 3 if op.tres_valores else 1
    vals = q["resistencia"]["valores"].reshape(-1, m)
    doc.tab(["Sondagem", *(["1 m acima (kN)", "Cota de projeto (kN)", "1 m abaixo (kN)"] if m == 3 else ["Cota de projeto (kN)"])],
            [[s.nome, *(num(a, 0) for a in l)] for s, l in zip(c.furos, vals)], f"Resistência prevista com {nome} de {num(x, k)} {un}")
    doc.p("A média e o coeficiente de variação (CV) desses valores descrevem o terreno:")
    dp = q["v_solo"] * q["R"]
    doc.eq(rf"\bar{{R}} = {t(q['R'], 1)}\ \mathrm{{kN}} \qquad v_{{solo}} = \frac{{s}}{{\bar{{R}}}} = \frac{{{t(dp, 1)}}}{{{t(q['R'], 1)}}} = {t(q['v_solo'], 3)}")
    doc.h(2, "Passo 4: função de desempenho")
    if normal:
        doc.p("A falha ocorre quando g é negativa. Com a distribuição normal, a variação do solo e o viés do método entram juntos na variável M, com o coeficiente de variação (CV) combinado:")
        doc.eq(r"g = \bar{R}\, M - G - Q")
        doc.eq(rf"v_R = \sqrt{{(1+v_{{solo}}^2)(1+v_M^2) - 1}} = {t(np.sqrt((1 + q['v_solo'] ** 2) * (1 + op.vies_cv ** 2) - 1), 3)}")
    else:
        doc.p("A falha ocorre quando g é negativa. V é a variação do solo, com média 1, e M é o viés do método:")
        doc.eq(r"g = \bar{R}\, V\, M - G - Q")
    doc.h(2, "Passo 5: índice de confiabilidade pelo FORM")
    doc.p(f"O algoritmo de Hasofer-Lind-Rackwitz-Fiessler (HL-RF) parte das medianas e chega ao ponto de projeto em {f.iteracoes} iterações, para o {nome} de {num(x, k)} {un}:")
    doc.eq(r"\mathbf{u}_{j+1} = \frac{\nabla G(\mathbf{u}_j)^T \mathbf{u}_j - G(\mathbf{u}_j)}{|\nabla G(\mathbf{u}_j)|^2}\, \nabla G(\mathbf{u}_j)")
    doc.tab(["Iteração", "Índice de confiabilidade (β)", "Função de desempenho G"], [[i + 1, num(b, 4), num(round(float(g), 5) + 0.0, 5)] for i, (b, g) in enumerate(zip(f.historico_beta, f.historico_G))],
            "Iterações do FORM", "G está dividida pela solicitação média. Na convergência, ela se anula.")
    nomes = {**NOMES, **({"resistencia": "Resistência relativa (M)"} if normal else {})}
    doc.tab(["Variável", "Média", "Ponto de projeto", "Importância (α²)"],
            [[nomes[a], num(q["problema"].variaveis[a].media, 2), num(xs, 2), num(f.importancia[a], 3)] for a, xs in f.x_estrela.items()], "Ponto de projeto e importância de cada variável",
            "O ponto de projeto é a combinação mais provável que leva à falha.", larguras=[6, 3, 3.5, 3.5])
    doc.eq(rf"\beta = {t(f.beta, 3)} \qquad p_f = \Phi(-\beta) = {t(100 * f.pf, 3)}\%")
    doc.h(2, "Passo 6: varredura da geometria")
    doc.p(f"O passo 5 é repetido para cada {nome} da faixa de busca. A figura mostra o resultado, e o Apêndice A traz todos os valores.")
    figs = {a: (b, d) for a, b, d in v.figuras()}
    doc.img(figs["inv_beta"][1], figs["inv_beta"][0])
    doc.h(2, "Passo 7: menor geometria que atinge o alvo")
    if alvo_ok and tr.alvo.iteracoes:
        doc.p("A varredura mostra entre quais valores a curva cruza o alvo. A bisseção divide esse intervalo ao meio até localizar o cruzamento:")
        doc.tab([f"Limite inferior ({un})", f"Limite superior ({un})", f"Ponto médio ({un})", "Índice de confiabilidade (β)", "Atende?"],
                [[num(a, k + 2), num(b, k + 2), num(z, k + 2), num(w, 3), "sim" if w >= v.beta_alvo else "não"] for a, b, z, w in tr.alvo.iteracoes], "Busca por bisseção")
        doc.p(f"O cruzamento fica em {num(tr.alvo.exato, k + 1)} {un}. O valor adotado é o primeiro da faixa de busca que atende: **{num(tr.alvo.adotado, k)} {un}**.")
    elif alvo_ok:
        doc.p(f"O primeiro valor da faixa já atende ao alvo: {num(tr.alvo.adotado, k)} {un}. Comece a busca por um valor menor.")
    else:
        doc.p(v.conclusao[0])
    if v.simulacao:
        doc.h(2, "Passo 8: conferência por simulação")
        doc.p("O FORM troca a superfície de falha por um plano. A simulação confere essa aproximação no ponto final. " + I.texto_simulacao(v) + f". O FORM deu {num(q['beta'])}.")
    doc.h(2, f"Passo {9 if v.simulacao else 8}: comparação com o fator de segurança global")
    doc.p(f"O fator de segurança (FS) global compara a resistência média prevista com a carga e exige {num(v.fs_norma, 1)}. Ele não depende da dispersão. A resistência média necessária é:")
    doc.eq(rf"\bar{{R}} \geq FS \cdot S = {t(v.fs_norma, 1)} \times {t(ac.S, 1)} = {t(v.fs_norma * ac.S, 1)}\ \mathrm{{kN}}")
    x1, x2 = xi(len(c.furos))
    doc.p(f"A norma também admite a resistência característica (Rk), com ξ1 de {num(x1)} e ξ2 de {num(x2)} para {len(c.furos)} {'sondagem' if len(c.furos) == 1 else 'sondagens'}, dividida por {num(FS_XI, 1)}. "
          "A tabela repete a busca para cada sondagem, com a estaca de referência da sua área de influência.")
    doc.tab(I.CAB_TRECHOS, I.linhas_trechos(v), f"{Nome} exigido por critério", "A linha de cada sondagem não inclui a variação entre sondagens nem a incerteza da distância até a estaca.",
            larguras=[2, 1.7, 2.1, 2.4, 2.4, 2.6, 2.6])
    if "inv_cv" in figs:
        doc.p(f"A dispersão decide quem governa. A figura mantém a resistência média do terreno e muda só o coeficiente de variação (CV). Em terreno e método pouco dispersos, a confiabilidade pede {nome} menor "
              "que a norma; com dispersão alta, pede maior." + (f" A virada ocorre em {num(v.cv_limite)}." if v.cv_limite else ""))
        doc.img(figs["inv_cv"][1], figs["inv_cv"][0])
    doc.h(2, f"Passo {10 if v.simulacao else 9}: custo total esperado")
    doc.p("O custo inicial por estaca soma a estaca, o bloco e a mobilização dividida pelo número de estacas" + ("" if comp else ". O custo por metro cresce com a área da seção") + ". O custo total esperado acrescenta o risco (Ang; Tang, 2007):")
    doc.eq(r"E[C] = C_0 + p_f\, C_f")
    i = custo["otimo"]
    o = tr.pontos[i]
    L = o["x"] if comp else op.comprimento
    cm = v.p["custo_metro"] * (1 if comp else (o["x"] / est.dimensao) ** 2)
    doc.p(f"Para o {nome} de menor custo, {num(o['x'], k)} {un}, com {custo['n']} estacas na obra:")
    doc.eq(rf"C_0 = {t(cm, 0)} \times {t(L, 1)} + {t(v.p['custo_bloco'], 0)} + \frac{{{t(v.p['custo_mobilizacao'], 0)}}}{{{custo['n']}}} = {t(custo['inicial'][i], 0)}\ \mathrm{{reais}}")
    doc.eq(rf"C_f = {t(v.p['falha_reforco'], 0)} + {t(v.p['falha_atraso'], 0)} + {t(v.p['falha_dano'], 0)} = {t(custo['falha'], 0)}\ \mathrm{{reais}}")
    doc.eq(rf"E[C] = {t(custo['inicial'][i], 0)} + {t(o['pf'], 5)} \times {t(custo['falha'], 0)} = {t(custo['total'][i], 0)}\ \mathrm{{reais}}")
    doc.img(figs["inv_custo"][1], figs["inv_custo"][0])
    doc.p("Estacas curtas são baratas, mas o risco domina. Estacas longas quase não têm risco, mas custam mais. O mínimo fica onde um metro a mais custa o mesmo que o risco que ele elimina. "
          "Bloco e mobilização deslocam a curva para cima sem mudar a posição do mínimo.")

    doc.h(1, "Limitações")
    doc.lista(v.avisos + [
        "A probabilidade de falha (pf) é a de uma estaca isolada, e não a do bloco como sistema.",
        "O custo da falha considera uma estaca por vez. Falhas simultâneas por erro comum do método custariam mais.",
        "Os fatores da NBR 6122 vêm de fontes secundárias e devem ser conferidos na edição vigente.",
        "A resistência estrutural da estaca não é verificada e pode limitar a carga."])
    doc.h(1, "Conclusão")
    for s in v.conclusao:
        doc.p(s)
    doc.apendice("Resultados da varredura")
    doc.tab([f"{Nome} ({un})", *I.CAB_VARREDURA], I.linhas_varredura(v), f"Confiabilidade e custo por {nome}", "Valores com todas as sondagens. Custos por estaca.", larguras=[1.7, 1.7, 1.6, 2, 2.6, 1.6, 1.6, 1.9])
    return doc
