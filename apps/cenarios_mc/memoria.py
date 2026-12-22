"""Memória de cálculo passo a passo do Monte Carlo de cenários, no padrão ABNT."""
from __future__ import annotations

from datetime import date

import numpy as np
from scipy import stats

from geotecnia.modelos_fs import FAIXAS
from nucleo import CONJUNTO, Variavel
from relatorio import Documento

from ..comum.formato import fpf, num
from . import siglas
from .analise import PROPRIA, TIPOS, Contexto, conclusao, descrever_mudancas, investigar, pct, texto_beta, texto_pf
from .passos import PASSOS, t

ABNT = "ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS."
REFS = {
    "zhang": "ZHANG, J. **Probability analysis in civil engineering**. Shanghai: Tongji University, [20--]. Curso on-line, capítulos 1 a 12. Disponível em: https://www.icourse163.org/en/mooc/course/TONGJI1-1458231167. Acesso em: 21 dez. 2026.",
    "melchers": "MELCHERS, R. E.; BECK, A. T. **Structural reliability analysis and prediction**. 3. ed. Hoboken: Wiley, 2018.",
    "ang": "ANG, A. H.-S.; TANG, W. H. **Probability concepts in engineering**. 2. ed. New York: Wiley, 2007.",
    "liu": "LIU, P.-L.; DER KIUREGHIAN, A. Multivariate distribution models with prescribed marginals and covariances. **Probabilistic Engineering Mechanics**, v. 1, n. 2, p. 105-112, 1986.",
    "jones": "JONES, A. L.; KRAMER, S. L.; ARDUINO, P. **Estimation of uncertainty in geotechnical properties for performance-based earthquake engineering**. Berkeley: Pacific Earthquake Engineering Research Center, 2002. (PEER Report 2002/16).",
    "youssef": "YOUSSEF ABDEL MASSIH, D. S.; SOUBRA, A.-H.; LOW, B. K. Reliability-based analysis and design of strip footings against bearing capacity failure. **Journal of Geotechnical and Geoenvironmental Engineering**, v. 134, n. 7, p. 917-928, 2008.",
    "nbr6122": f"{ABNT} **NBR 6122**: projeto e execução de fundações. Rio de Janeiro: ABNT, 2022.",
    "nbr11682": f"{ABNT} **NBR 11682**: estabilidade de encostas. Rio de Janeiro: ABNT, 2009.",
    "terzaghi": "TERZAGHI, K. **Theoretical soil mechanics**. New York: Wiley, 1943.",
    "coduto": "CODUTO, D. P. **Foundation design**: principles and practices. 2. ed. Upper Saddle River: Prentice Hall, 2001.",
    "meyerhof": "MEYERHOF, G. G. Some recent research on the bearing capacity of foundations. **Canadian Geotechnical Journal**, v. 1, n. 1, p. 16-26, 1963.",
    "vesic": "VESIĆ, A. S. Analysis of ultimate loads of shallow foundations. **Journal of the Soil Mechanics and Foundations Division**, New York, v. 99, n. SM1, p. 45-73, 1973.",
    "alonso": "ALONSO, U. R. **Exercícios de fundações**. São Paulo: Edgard Blücher, 1983.",
    "aoki75": "AOKI, N.; VELLOSO, D. A. An approximate method to estimate the bearing capacity of piles. In: CONGRESSO PANAMERICANO DE MECÂNICA DOS SOLOS E ENGENHARIA DE FUNDAÇÕES, 5., 1975, Buenos Aires. **Anais** [...]. Buenos Aires: [s. n.], 1975.",
    "decourt": "DÉCOURT, L.; QUARESMA, A. R. Capacidade de carga de estacas a partir de valores de SPT. In: CONGRESSO BRASILEIRO DE MECÂNICA DOS SOLOS E ENGENHARIA DE FUNDAÇÕES, 6., 1978, Rio de Janeiro. **Anais** [...]. Rio de Janeiro: [s. n.], 1978.",
    "teixeira": "TEIXEIRA, A. H. Projeto e execução de fundações. In: SEMINÁRIO DE ENGENHARIA DE FUNDAÇÕES ESPECIAIS E GEOTECNIA, 3., 1996, São Paulo. **Anais** [...]. São Paulo: [s. n.], 1996.",
    "rankine": "RANKINE, W. J. M. On the stability of loose earth. **Philosophical Transactions of the Royal Society of London**, v. 147, p. 9-27, 1857.",
}
METODO = {  # (chave da referência, citação)
    "Terzaghi": (("terzaghi", "coduto"), "Terzaghi (1943), com o fator Nγ aproximado pela expressão de Coduto (2001)"), "Meyerhof": (("meyerhof",), "Meyerhof (1963)"),
    "Vesić": (("vesic",), "Vesić (1973)"), "Curso (Brinch Hansen)": (("zhang",), "Brinch Hansen, na versão do curso de Zhang ([20--])"),
    "Aoki-Velloso": (("aoki75",), "Aoki e Velloso (1975)"), "Décourt-Quaresma": (("decourt",), "Décourt e Quaresma (1978)"), "Teixeira": (("teixeira",), "Teixeira (1996)"),
    "N_SPT (Alonso)": (("alonso",), "Alonso (1983)"), "Teórico (Vesić)": (("vesic",), "Vesić (1973)"),
}
FIXO = {"muro": (("rankine", "vesic"), "Rankine (1857) para os empuxos e Vesić (1973) para a capacidade de carga"), "talude": ((), "equilíbrio limite do talude infinito"),
        PROPRIA: ((), "fórmula informada pelo usuário")}
OBJETO = {"sapata": "uma sapata", "estaca": "uma estaca", "tubulao": "um tubulão", "muro": "um muro de arrimo", "talude": "um talude infinito", PROPRIA: "um problema com fórmula própria"}


def _var(v, e):
    """Descrição de uma entrada nas tabelas."""
    if isinstance(v, Variavel):
        return [TIPOS[v.tipo], num(v.media, 3 if abs(v.media) < 1 else 2), num(v.cv), num(v.desvio, 3 if v.desvio < 1 else 2)]
    return ["Valor fixo", num(v, 3 if abs(v) < 1 and v else 2), "–", "–"]


def montar(c: Contexto, verif: str | None = None) -> Documento:
    """Monta a memória. O caso base é calculado por extenso; os cenários repetem o roteiro e saem em tabelas."""
    p, m, base = c.p, c.modelo, c.resultados[0]
    varias = len(c.fs_min) > 1
    verif = verif if verif in c.verificacoes else c.principal
    foco = c.critica if verif == CONJUNTO else verif   # verificação isolada detalhada
    sb, sf = base.saidas[verif], base.saidas[foco]
    hoje = date.today()
    doc = Documento(p["obra"] or m.nome, "Memória de cálculo: simulação de Monte Carlo de cenários do fator de segurança", {
        "empresa": p["empresa"], "autor": p["autor"], "local": p["local"], "ano": str(hoje.year),
        "natureza": f"Relatório técnico com memória de cálculo da confiabilidade de {OBJETO[m.chave]} por simulação de Monte Carlo"
                    + (f", referente à obra {p['obra']}" if p["obra"] else "") + (". Dados fictícios, só para demonstração." if p["ficticio"] else ".")})
    doc.siglas, doc.simbolos = siglas.SIGLAS, siglas.SIMBOLOS
    refs_m, como = METODO.get(c.opcoes.get("metodo"), FIXO.get(m.chave))
    faixas = {e.faixa for e in c.entradas if e.faixa and isinstance(c.base[e.chave], Variavel)}
    raras = any(x.metodo != "Monte Carlo" for r in c.resultados for x in r.saidas.values())
    usadas = {"zhang", "ang", *refs_m, *(["melchers"] if raras else [])}
    usadas |= {"jones"} if faixas & {"gama", "phi", "nspt"} else set()
    tem_c_phi = any({c.por_chave(a).faixa, c.por_chave(b).faixa} == {"c", "phi"} for a, b in c.correlacao)
    usadas |= {"youssef"} if "c" in faixas or tem_c_phi else set()
    usadas |= {"liu"} if c.correlacao else set()
    norma = {"sapata": "nbr6122", "estaca": "nbr6122", "tubulao": "nbr6122", "muro": "nbr11682", "talude": "nbr11682"}.get(m.chave)
    if norma:
        usadas.add(norma)
    doc.refs = [REFS[k] for k in usadas]
    concl = conclusao(c, verif)
    doc.resumo = (("Os dados deste relatório são fictícios e servem só para demonstração. " if p["ficticio"] else "") + f"Este relatório calcula a distribuição do fator de segurança (FS) de {OBJETO[m.chave]} "
                  f"por simulação de Monte Carlo e compara {len(c.resultados)} {'cenários' if len(c.resultados) > 1 else 'cenário'}. " + " ".join(concl))
    doc.palavras = ["fator de segurança", "simulação de Monte Carlo", "probabilidade de falha", "confiabilidade", m.nome.lower()]

    doc.h(1, "Introdução")
    doc.p(f"O objetivo é avaliar a segurança de {OBJETO[m.chave]} considerando a variação natural do solo e das cargas. {m.descricao}")
    if p["ficticio"]:
        doc.p("**Os dados são fictícios e servem só para demonstração. Não usar em projeto.**")
    doc.p("O cálculo usual adota um valor para cada parâmetro e chega a um único fator de segurança (FS). Como os parâmetros variam, o fator de segurança (FS) também varia. A simulação de Monte Carlo "
          "sorteia milhares de combinações possíveis dos parâmetros, calcula o fator de segurança (FS) de cada uma e conta quantas falham (Zhang, [20--]).")
    doc.p("O relatório apresenta os conceitos, os dados, a memória de cálculo passo a passo do caso base, a comparação entre os cenários, a verificação dos critérios e a conclusão.")

    doc.h(1, "Conceitos usados no cálculo")
    doc.p("**Fator de segurança (FS).** É a resistência dividida pela solicitação. A falha ocorre quando o valor fica abaixo de 1.")
    doc.p("**Variável aleatória.** É um parâmetro que não tem um valor único. É descrito por uma média, por uma dispersão e por uma distribuição, que diz quais valores são mais prováveis.")
    doc.p("**Coeficiente de variação (CV).** É o desvio padrão dividido pela média. Mede o quanto os valores se espalham.")
    doc.p("**Probabilidade de falha (pf).** É a chance de o fator de segurança (FS) ficar abaixo de 1. Uma probabilidade de 0,1% equivale a uma falha em cada 1.000 casos.")
    doc.p("**Índice de confiabilidade (β).** É a distância entre o projeto e a falha, em desvios padrão. Quanto maior, mais seguro.")
    doc.p("**Cenário.** É uma condição de projeto diferente, por exemplo nível d'água alto. Todos os cenários usam os mesmos números sorteados, e por isso a diferença entre eles vem só do cenário.")

    # ------------------------------------------------------------ dados
    doc.h(1, "Dados de entrada")
    if m.opcoes:
        doc.tab(["Item", "Opção adotada"], [["Modelo", m.nome], *[[o.nome, c.opcoes[o.chave]] for o in m.opcoes]], "Modelo e opções de cálculo", larguras=[6, 10])
    doc.p(f"O modelo de cálculo segue {como}." if m.chave != PROPRIA else "O modelo de cálculo é a fórmula informada pelo usuário, apresentada no passo 1.")
    doc.tab(["Entrada", "Unidade", "Distribuição", "Média ou valor", "Coeficiente de variação (CV)", "Desvio padrão"],
            [[c.rotulo(e.chave), e.unidade or "–", *_var(c.base[e.chave], e)] for e in c.entradas], "Entradas do caso base", fonte="dados do usuário", larguras=[5.2, 1.6, 2.4, 2, 2.4, 1.9])
    if faixas:
        ordem = [k for k in FAIXAS if k in faixas]
        nomes = {"gama": "Peso específico", "phi": "Ângulo de atrito efetivo", "c": "Coesão efetiva", "nspt": "Índice de resistência à penetração (N_SPT)", "G": "Carga permanente", "Q": "Carga variável", "vies": "Viés do método"}
        doc.p("A tabela a seguir traz faixas de coeficiente de variação (CV) da literatura, para comparação. Elas não substituem os ensaios do local.")
        doc.tab(["Parâmetro", "Faixa e fonte"], [[nomes[k], FAIXAS[k][3]] for k in ordem], "Faixas de coeficiente de variação (CV) da literatura", larguras=[5, 11])
    if c.correlacao:
        doc.tab(["Par de variáveis", "Coeficiente de correlação (ρ)"], [[f"{c.rotulo(a)} e {c.rotulo(b)}", num(r)] for (a, b), r in c.correlacao.items()], "Correlações entre as variáveis", fonte="dados do usuário", larguras=[11, 5])
        if tem_c_phi:
            doc.p("A coesão e o ângulo de atrito costumam ter correlação negativa. Youssef Abdel Massih, Soubra e Low (2008) reúnem valores de -0,24 a -0,70 publicados por vários autores.")
    if c.cenarios:
        doc.tab(["Cenário", "O que muda em relação ao caso base"], [["Caso base", "nada"], *[[x.nome, descrever_mudancas(c, x)] for x in c.cenarios]], "Cenários analisados", fonte="dados do usuário", larguras=[5, 11])
    doc.tab(["Item", "Valor"], [["Simulações iniciais", num(p["n_inicial"], 0)], ["Máximo de simulações por cenário", num(p["n_max"], 0)],
                                ["Coeficiente de variação (CV) máximo da estimativa da probabilidade de falha (pf)", num(p["cv_alvo"])], ["Semente dos números aleatórios", str(p["semente"])],
                                *[[f"Fator de segurança (FS) mínimo, {s.lower()}", num(v)] for s, v in c.fs_min.items()], ["Índice de confiabilidade (β) alvo", num(c.beta_alvo)]],
            "Parâmetros da simulação e critérios", "A mesma semente reproduz exatamente os mesmos sorteios.", larguras=[11, 5])

    # ------------------------------------------------------------ memória
    doc.h(1, "Memória de cálculo do caso base")
    med = {k: v.media if isinstance(v, Variavel) else v for k, v in c.base.items()}
    doc.h(2, "Passo 1: fator de segurança com os valores médios")
    doc.p("O primeiro passo é o cálculo usual, com cada entrada no seu valor médio. É a mesma conta que a simulação repete depois com os valores sorteados.")
    opc = {**c.opcoes, "_formula": p["formula"]}
    PASSOS[m.chave](doc, med, opc, m.calcular(med, c.opcoes))
    if varias:
        doc.p(f"O muro falha se qualquer verificação falhar. Por isso, o fator de segurança (FS) do conjunto é o menor dos {len(c.fs_min)}: {num(base.saidas[CONJUNTO].fs_medios)}.")

    doc.h(2, "Passo 2: distribuição de cada variável aleatória")
    aleat = [e for e in c.entradas if isinstance(c.base[e.chave], Variavel)]
    doc.p(f"São {len(aleat)} variáveis aleatórias. Cada distribuição tem parâmetros internos, calculados a partir da média (μ) e do coeficiente de variação (v) (Ang; Tang, 2007)." if len(aleat) > 1 else
          "Há uma variável aleatória. A distribuição tem parâmetros internos, calculados a partir da média (μ) e do coeficiente de variação (v) (Ang; Tang, 2007).")
    tipos = {c.base[e.chave].tipo for e in aleat}
    if "lognormal" in tipos:
        e = next(x for x in aleat if c.base[x.chave].tipo == "lognormal")
        v = c.base[e.chave]
        doc.p(f"**Lognormal.** Só admite valores positivos. Exemplo para {c.rotulo(e.chave)}:")
        doc.eq(rf"\zeta = \sqrt{{\ln(1 + v^2)}} = \sqrt{{\ln(1 + {t(v.cv, 3)}^2)}} = {t(v.parametros['zeta'], 4)} \qquad \lambda = \ln\mu - \frac{{\zeta^2}}{{2}} = \ln {t(v.media)} - \frac{{{t(v.parametros['zeta'], 4)}^2}}{{2}} = {t(v.parametros['lambda'], 4)}")
        doc.eq(r"x = e^{\lambda + \zeta z}")
    if "normal" in tipos:
        doc.p("**Normal.** É simétrica em torno da média:")
        doc.eq(r"x = \mu + \sigma\,z = \mu\,(1 + v\,z)")
    outros = tipos - {"normal", "lognormal"}
    if outros:
        txt = {"gumbel": "Gumbel, usada para valores máximos, como a carga variável", "uniforme": "uniforme", "triangular": "triangular simétrica", "gama": "gama", "weibull": "Weibull"}
        doc.p(f"**Demais distribuições** ({'; '.join(txt[k] for k in sorted(outros))}). O valor sai da inversa da distribuição acumulada (F), em que Φ é a acumulada da normal padrão:")
        doc.eq(r"x = F^{-1}[\Phi(z)]")

    n_pass = 3
    doc.h(2, "Passo 3: sorteio dos valores")
    doc.p("Para cada variável, sorteia-se um número z da normal padrão, com média 0 e desvio padrão 1, e as equações do passo 2 o convertem no valor da variável.")
    if c.correlacao:
        (a, b), r = next(iter(c.correlacao.items()))
        nat = _nataf(c)
        r0 = nat.get((a, b), r)
        doc.p(f"Variáveis correlacionadas precisam de números z também correlacionados. Para o par {c.rotulo(a)} e {c.rotulo(b)}, a correlação pedida é {num(r)}. A transformação de Nataf corrige esse "
              f"valor por causa da forma das distribuições (Liu; Der Kiureghian, 1986), e resulta em ρ0 = {num(r0, 3)}. Com dois sorteios independentes u1 e u2:")
        doc.eq(rf"z_1 = u_1 \qquad z_2 = \rho_0\,u_1 + \sqrt{{1 - \rho_0^2}}\,u_2 = {t(r0, 3)}\,u_1 + {t(np.sqrt(1 - r0 ** 2), 3)}\,u_2")
        doc.p("Com mais variáveis, a mesma ideia é feita com a decomposição de Cholesky da matriz de correlação (Zhang, [20--]).")
    doc.p("A tabela mostra a primeira simulação por extenso.")
    x1 = {k: float(v[0]) for k, v in base.X.items()}
    doc.tab(["Variável", "Número sorteado (z)", "Valor obtido", "Unidade"], [[c.rotulo(e.chave), num(base.z[e.chave], 4), num(x1[e.chave], 3), e.unidade or "–"] for e in aleat], "Primeira simulação do caso base", larguras=[7, 3, 3, 3])
    doc.p("Com esses valores e as entradas fixas, a conta do passo 1 dá:")
    doc.eq(r" \qquad ".join(rf"FS_{{{i}}}^{{(1)}} = {t(s.amostra[0], 3)}" if varias else rf"FS^{{(1)}} = {t(s.amostra[0], 3)}" for i, s in enumerate([base.saidas[k] for k in c.fs_min], 1)))
    if varias:
        doc.p("Os índices seguem a ordem das verificações: " + "; ".join(f"{i}, {k.lower()}" for i, k in enumerate(c.fs_min, 1)) + ".")
    falhou = min(s.amostra[0] for s in base.saidas.values()) < 1
    doc.p(f"Esta simulação {'conta como falha' if falhou else 'não falha'}, porque o {'menor ' if varias else ''}fator de segurança (FS) é {'menor' if falhou else 'maior'} que 1. O mesmo é repetido {num(len(sb.amostra), 0)} vezes.")

    n_pass = 4
    doc.h(2, "Passo 4: probabilidade de falha")
    if varias:
        doc.p(f"A partir daqui, detalha-se a verificação de {foco.lower()}, a de maior probabilidade de falha (pf) no caso base. As outras estão no Apêndice A." if verif == CONJUNTO else f"A partir daqui, detalha-se a verificação de {foco.lower()}.")
    n = len(sf.amostra)
    doc.p("A estimativa direta é a fração das simulações com fator de segurança (FS) menor que 1. A sua precisão é medida pelo coeficiente de variação (CV) da estimativa (Zhang, [20--]):")
    doc.eq(rf"\hat{{p}}_f = \frac{{n_{{falhas}}}}{{N}} = \frac{{{t(sf.falhas, 0)}}}{{{t(n, 0)}}} = {_cientifico(sf.falhas / n)}")
    if sf.falhas:
        cvmc = float(np.sqrt((n - sf.falhas) / (n * sf.falhas)))
        doc.eq(rf"CV(\hat{{p}}_f) = \sqrt{{\frac{{1 - \hat{{p}}_f}}{{N\,\hat{{p}}_f}}}} = {t(cvmc, 3)}")
    if sf.metodo == "Monte Carlo":
        if np.isfinite(sf.cv_pf) and sf.cv_pf <= c.motor.cv_alvo * 1.02:
            doc.p(f"O programa começou com {num(p['n_inicial'], 0)} simulações e parou em {num(n, 0)}, quando o coeficiente de variação (CV) de todas as estimativas ficou dentro do limite de {num(p['cv_alvo'])}. "
                  f"O intervalo de confiança de 95% da probabilidade de falha (pf) vai de {pct(sf.ic[0])} a {pct(sf.ic[1])}.")
        else:
            doc.p(f"A precisão desejada não foi atingida. O intervalo de confiança de 95% da probabilidade de falha (pf) vai de {pct(sf.ic[0])} a {pct(sf.ic[1])}.")
    else:
        doc.p(f"As falhas são raras demais para a contagem direta: seriam necessárias mais de {num(p['n_max'], 0)} simulações para a precisão desejada. O programa trocou então para a **amostragem por importância** "
              "(Melchers; Beck, 2018). Os sorteios passam a ser centrados no ponto de projeto (u*), a combinação mais provável que leva à falha, e cada falha recebe um peso (w) que corrige essa mudança:")
        doc.eq(r"\hat{p}_f = \frac{1}{N}\sum I(FS < 1)\,w \qquad w = \exp\left(-\mathbf{u}\cdot\mathbf{u}^* + \frac{1}{2}|\mathbf{u}^*|^2\right)")
        doc.p(f"Com {num(sf.n, 0)} simulações, a probabilidade de falha (pf) é {_sci_texto(sf.pf)}, com coeficiente de variação (CV) de {num(sf.cv_pf, 3)}.")
    doc.p("O índice de confiabilidade (β) equivalente é:")
    if np.isfinite(sf.beta):
        doc.eq(rf"\beta = -\Phi^{{-1}}(p_f) = -\Phi^{{-1}}({_cientifico(sf.pf)}) = {t(sf.beta)}")
    else:
        doc.p(f"Índice de confiabilidade (β) {texto_beta(sf)}.")
    if sf.falhas >= 10:
        doc.img(c.figura("convergencia", foco), f"Convergência da probabilidade de falha (pf), {foco.lower()}")
        doc.p("A curva se estabiliza com o aumento do número de simulações, e a faixa do intervalo de confiança se estreita.")
    if verif == CONJUNTO:
        doc.p(f"Para o conjunto, conta-se a simulação em que qualquer verificação falha. A probabilidade de falha (pf) do conjunto é {texto_pf(sb)} e o índice de confiabilidade (β) é {texto_beta(sb)}.")

    doc.h(2, "Passo 5: distribuição do fator de segurança")
    doc.p("Os valores simulados são resumidos pela média, pelo desvio padrão e pelos quantis:")
    doc.eq(rf"\overline{{FS}} = \frac{{\sum FS_i}}{{N}} = {t(sf.media, 3)} \qquad s_{{FS}} = \sqrt{{\frac{{\sum (FS_i - \overline{{FS}})^2}}{{N - 1}}}} = {t(sf.desvio, 3)}")
    doc.p(f"O quantil de 5% é {num(sf.q05)} e o de 95% é {num(sf.q95)}. Em 90% das simulações, o fator de segurança (FS) fica entre esses dois valores.")
    doc.img(c.figura("histograma", foco), f"Histograma do fator de segurança (FS) no caso base, {foco.lower()}")
    doc.img(c.figura("acumulada", foco), f"Curva acumulada do fator de segurança (FS) no caso base, {foco.lower()}")
    k = int(np.sum(sf.amostra < c.fs_min[foco]))
    doc.p("A curva acumulada mostra a porcentagem de simulações abaixo de cada valor. A chance de o fator de segurança (FS) ficar abaixo do mínimo exigido é:")
    doc.eq(rf"P(FS < {t(c.fs_min[foco], 1)}) = \frac{{{t(k, 0)}}}{{{t(n, 0)}}} = {t(100 * k / n)}\%")
    doc.p("Ficar abaixo do mínimo não é falhar. O mínimo da norma já contém uma margem para cobrir a variação dos parâmetros.")

    doc.h(2, "Passo 6: análise de sensibilidade")
    doc.p("O gráfico de tornado varia uma entrada por vez, do quantil de 10% ao de 90%, com as outras na média. Quanto mais larga a barra, maior o efeito.")
    doc.img(c.figura("tornado", foco), f"Tornado do fator de segurança (FS), {foco.lower()}")
    doc.p("A correlação de postos de Spearman (ρs) usa todas as simulações. Compara a ordem dos valores da entrada com a ordem dos fatores de segurança (FS): perto de 1 ou de -1, a entrada comanda o resultado; perto de zero, quase não influi.")
    doc.img(c.figura("postos", foco), f"Correlação de postos entre as entradas e o fator de segurança (FS), {foco.lower()}")
    doc.tab(["Entrada", "FS no quantil de 10%", "FS no quantil de 90%", "Variação do FS", "Correlação de postos (ρs)"], [[c.rotulo(e), num(a), num(b), num(abs(b - a)), num(sf.postos[e])] for e, a, b in sf.tornado],
            "Sensibilidade do fator de segurança (FS)", larguras=[6, 2.5, 2.5, 2.3, 2.7])
    inv = investigar(c, sf)
    if inv:
        doc.p(inv)
    if c.correlacao:
        doc.p("Entre variáveis correlacionadas, a correlação de postos mistura o efeito da própria entrada com o da outra. Nesse caso, o tornado mostra melhor o efeito isolado.")

    # ------------------------------------------------------------ cenários
    if c.cenarios:
        doc.h(1, "Comparação dos cenários")
        doc.p("Cada cenário repete os passos 1 a 6 com as mudanças indicadas e com os mesmos números sorteados.")
        doc.tab(["Cenário", "FS com as médias", "FS médio", "Quantil de 5%", "Chance de FS menor que o mínimo", "Probabilidade de falha (pf)", "Índice de confiabilidade (β)"],
                [[nn, num(s.fs_medios), num(s.media), num(s.q05), pct(s.p_norma), texto_pf(s), texto_beta(s)] for nn, s in c.serie(verif)], f"Resultados por cenário, {_vn(verif)}", "FS é o fator de segurança.",
                larguras=[3.2, 1.6, 1.3, 1.6, 2.2, 3.1, 2.7])
        doc.img(c.figura("acumuladas", verif), f"Curvas acumuladas do fator de segurança (FS) por cenário, {_vn(verif)}")
        doc.p("Quanto mais à esquerda a curva, menos seguro o cenário.")
        doc.img(c.figura("betas", verif), f"Índice de confiabilidade (β) por cenário, {_vn(verif)}")
        b = sb
        for nn, s in c.serie(verif)[1:]:
            if b.pf > 0 and s.pf > 0:
                r = s.pf / b.pf
                efeito = f"a probabilidade de falha (pf) {'aumenta' if r > 1 else 'diminui'} {_vezes(r if r > 1 else 1 / r)}" if not .95 < r < 1.05 else "a probabilidade de falha (pf) quase não muda"
                doc.p(f"**{nn}.** O fator de segurança (FS) com as médias passa de {num(b.fs_medios)} para {num(s.fs_medios)}, e {efeito}.")

    doc.h(1, "Verificação dos critérios")
    lin = []
    for r in c.resultados:
        for s_, x in r.saidas.items():
            if s_ == CONJUNTO:
                continue
            lin.append([r.nome, s_, f"{num(x.fs_medios)} (mínimo {num(c.fs_min[s_])})", "Atende" if x.fs_medios >= c.fs_min[s_] else "Não atende", f"{texto_beta(x)} (alvo {num(c.beta_alvo)})", "Atende" if x.beta >= c.beta_alvo else "Não atende"])
    if norma:
        cit = {"nbr6122": "NBR 6122 (ABNT, 2022)", "nbr11682": "NBR 11682 (ABNT, 2009)"}[norma]
        dif = [s for s, v, _ in m.saidas if abs(v - c.fs_min[s]) > 1e-9]
        doc.p(f"O fator de segurança (FS) com os valores médios é comparado com o mínimo da {cit}" + (", alterado pelo usuário" if dif else "") + ". O índice de confiabilidade (β) é comparado com o alvo adotado.")
        doc.p("Os mínimos vieram de fontes secundárias e devem ser conferidos na edição vigente da norma. A norma pede valores característicos ou de projeto, que podem ser mais conservadores que as médias usadas aqui.")
    else:
        doc.p("O fator de segurança (FS) com os valores médios é comparado com o mínimo informado pelo usuário, e o índice de confiabilidade (β), com o alvo adotado.")
    doc.tab(["Cenário", "Verificação", "Fator de segurança (FS)", "Situação", "Índice de confiabilidade (β)", "Situação"], lin, "Verificação do fator de segurança (FS) e da confiabilidade", larguras=[3.2, 3.2, 3.2, 1.9, 2.8, 1.9])

    doc.h(1, "Limitações")
    doc.lista(c.avisos + list(m.limitacoes) + ["Os valores são tratados como médias de todo o volume de solo envolvido. A variação de ponto a ponto, medida em ensaios isolados, é maior que a dessa média.",
                                               "A probabilidade de falha (pf) depende das distribuições e dos coeficientes de variação (CV) adotados, sobretudo quando é muito pequena."])
    doc.h(1, "Conclusão")
    for x in concl:
        doc.p(x)

    doc.apendice("Resultados de todas as verificações")
    if raras:
        doc.p("Nos casos de falha muito rara, a probabilidade de falha (pf) vem da amostragem por importância (Melchers; Beck, 2018), que concentra os sorteios perto da falha e corrige o resultado com pesos.")
    doc.tab(["Cenário", "Verificação", "FS médio", "Desvio padrão", "Quantil de 5%", "Quantil de 95%", "Probabilidade de falha (pf)", "β", "Método", "Simulações"],
            [[r.nome, "Conjunto" if s_ == CONJUNTO else s_, num(x.media), num(x.desvio), num(x.q05), num(x.q95), texto_pf(x), texto_beta(x), "MC" if x.metodo == "Monte Carlo" else "AI", num(x.n, 0)] for r in c.resultados for s_, x in r.saidas.items()],
            "Resultados por cenário e verificação", "FS é o fator de segurança e β, o índice de confiabilidade. MC é a simulação de Monte Carlo direta e AI, a amostragem por importância.",
            larguras=[2.2, 2.2, 1.2, 1.4, 1.35, 1.35, 2.3, 1.0, 1.4, 2.0])
    return doc


def _nataf(c):
    from nucleo.transformacao import correlacao_nataf
    return {(a, b): correlacao_nataf(c.base[a], c.base[b], r) for (a, b), r in c.correlacao.items() if isinstance(c.base[a], Variavel) and isinstance(c.base[b], Variavel)}


def _vn(v):
    return "conjunto das verificações" if v == CONJUNTO else v.lower()


def _cientifico(x):
    """Número para equação: decimal comum ou potência de dez."""
    if x == 0:
        return "0"
    if x >= .001:
        return t(x, 4)
    e = int(np.floor(np.log10(x)))
    return rf"{t(x / 10 ** e)} \times 10^{{{e}}}"


def _sci_texto(x):
    return fpf(x)


def _vezes(r):
    if r >= 1e6:
        return "mais de 1 milhão de vezes"
    return f"cerca de {num(float(f'{r:.2g}'), 1 if r < 10 else 0)} vezes"
