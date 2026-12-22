"""Memória de cálculo passo a passo da comparação de métodos, no padrão ABNT."""
from __future__ import annotations

from datetime import date

import numpy as np

from nucleo import CONJUNTO, Variavel
from relatorio import Documento

from ..cenarios_mc.memoria import FIXO, METODO, OBJETO, REFS as REFS4, _cientifico, _var
from ..cenarios_mc.passos import PASSOS, t
from ..comum.formato import num
from . import siglas
from .analise import (CURTOS, PROPRIA, Contexto, conclusao, erro_pf_texto, figura, n_minimo, nome_metodo, nota_fatores, parcelas, pf_texto, sinal, situacao, tabela_curso,
                      tabela_fatores, tabela_formas, tabela_iteracoes, tabela_sensibilidade, texto_invariancia)

REFS = {**{k: REFS4[k] for k in REFS4},
        "hasofer": "HASOFER, A. M.; LIND, N. C. Exact and invariant second-moment code format. **Journal of the Engineering Mechanics Division**, New York, v. 100, n. EM1, p. 111-121, 1974.",
        "rackwitz": "RACKWITZ, R.; FIESSLER, B. Structural reliability under combined random load sequences. **Computers & Structures**, v. 9, n. 5, p. 489-494, 1978.",
        "rosenblueth": "ROSENBLUETH, E. Point estimates for probability moments. **Proceedings of the National Academy of Sciences**, v. 72, n. 10, p. 3812-3814, 1975.",
        "derk": "DER KIUREGHIAN, A. First- and second-order reliability methods. In: NIKOLAIDIS, E.; GHIOCEL, D. M.; SINGHAL, S. (ed.). **Engineering design reliability handbook**. Boca Raton: CRC Press, 2005. cap. 14."}


def _v(x):
    """Número para equação com casas conforme a grandeza."""
    a = abs(x)
    return t(x, 1 if a >= 1000 else 2 if a >= 10 else 4)


def montar(c: Contexto) -> Documento:
    p, m, r = c.p, c.modelo, c.r
    f, pe, fo, ref = r.fosm, r.pem, r.form, r.referencia
    n, fs = c.problema.d, c.e_fs
    lim = c.limite
    objeto = OBJETO[m.chave]
    hoje = date.today()
    doc = Documento(p["obra"] or m.nome, "Memória de cálculo: comparação de métodos de confiabilidade", {
        "empresa": p["empresa"], "autor": p["autor"], "local": p["local"], "ano": str(hoje.year),
        "natureza": f"Relatório técnico com memória de cálculo da confiabilidade de {objeto} por quatro métodos" + (". Dados fictícios, só para demonstração." if p["ficticio"] else ".")})
    doc.siglas, doc.simbolos = siglas.SIGLAS, siglas.SIMBOLOS
    refs_m, como = METODO.get(c.opcoes.get("metodo"), FIXO.get(m.chave))
    usadas = {"zhang", "hasofer", "rackwitz", "rosenblueth", *refs_m} | ({"melchers"} if ref is not r.monte_carlo else set()) | ({"liu", "derk"} if c.correlacao else set())
    concl = conclusao(c)
    doc.resumo = (("Os dados deste relatório são fictícios e servem só para demonstração. " if p["ficticio"] else "") +
                  f"Este relatório calcula a confiabilidade de {objeto} por quatro métodos e compara a precisão e o custo de cada um. " + " ".join(concl))
    doc.palavras = ["confiabilidade", "índice de confiabilidade", "ponto de projeto", "simulação de Monte Carlo", "fatores parciais"]

    doc.h(1, "Introdução")
    doc.p(f"O objetivo é resolver o mesmo problema de confiabilidade por quatro métodos e mostrar quando cada um é suficiente. {m.descricao if m.chave != PROPRIA else 'A função de desempenho foi informada como fórmula.'}")
    if p["ficticio"]:
        doc.p("**Os dados são fictícios e servem só para demonstração. Não usar em projeto.**")
    doc.p("Os métodos são o de primeira ordem pela média (FOSM), o das estimativas pontuais de Rosenblueth (PEM), o avançado de primeira ordem (FORM) e a simulação de Monte Carlo, que serve de referência (Zhang, [20--]).")

    doc.h(1, "Conceitos usados no cálculo")
    doc.p("**Função de desempenho (g).** Mede a folga até a falha. " + ("Aqui é o fator de segurança (FS) menos 1. A falha ocorre quando o fator de segurança (FS) fica abaixo de 1." if fs else "A falha ocorre quando g é menor que zero."))
    doc.p("**Índice de confiabilidade (β).** É a distância entre o projeto e a falha, em desvios padrão. Quanto maior, mais seguro.")
    doc.p("**Probabilidade de falha (pf).** É a chance de a função de desempenho indicar falha. Nos métodos aproximados, sai do índice de confiabilidade (β):")
    doc.eq(r"p_f = \Phi(-\beta)")
    doc.p("**Espaço normal padrão.** Cada variável é convertida para uma variável u, de média 0 e desvio padrão 1. Nesse espaço, a distância até a origem mede o quanto uma combinação de valores é improvável.")
    doc.p("**Ponto de projeto.** É o ponto da superfície de falha mais próximo da origem: a combinação mais provável de valores que leva à falha.")

    doc.h(1, "Dados de entrada")
    if m.opcoes:
        doc.tab(["Item", "Opção adotada"], [["Modelo", m.nome], *[[o.nome, c.opcoes[o.chave]] for o in m.opcoes], ["Verificação", c.verificacao]], "Modelo e opções de cálculo", larguras=[6, 10])
    doc.p(f"O modelo de cálculo segue {como}." if m.chave != PROPRIA else "O modelo de cálculo é a fórmula apresentada no passo 1.")
    doc.tab(["Entrada", "Unidade", "Distribuição", "Média ou valor", "Coeficiente de variação (CV)", "Desvio padrão"], [[c.rotulo(e.chave), e.unidade or "–", *_var(c.base[e.chave], e)] for e in c.entradas],
            "Entradas do problema", fonte="dados do usuário", larguras=[5.2, 1.6, 2.4, 2, 2.4, 1.9])
    if c.correlacao:
        doc.tab(["Par de variáveis", "Coeficiente de correlação (ρ)"], [[f"{c.rotulo(a)} e {c.rotulo(b)}", num(q)] for (a, b), q in c.correlacao.items()], "Correlações entre as variáveis", fonte="dados do usuário", larguras=[11, 5])
    doc.tab(["Item", "Valor"], [["Diferença aceita no índice de confiabilidade (β)", num(r.tolerancia)], ["Coeficiente de variação (CV) pedido para a referência", num(p["cv_ref"], 3)], ["Semente dos números aleatórios", str(p["semente"])]],
            "Critérios da comparação", "A diferença aceita é uma escolha do usuário, e não um valor de norma.", larguras=[11, 5])

    # ------------------------------------------------------------ passos
    doc.h(1, "Memória de cálculo")
    med = {k: v.media if isinstance(v, Variavel) else v for k, v in c.base.items()}
    doc.h(2, "Passo 1: função de desempenho no ponto das médias")
    doc.p("Todas as entradas ficam no seu valor médio.")
    PASSOS[m.chave](doc, med, {**c.opcoes, "_formula": p["formula"]}, m.calcular(med, c.opcoes))
    if c.verificacao == CONJUNTO:
        doc.p("O conjunto falha se qualquer verificação falhar. Por isso, o fator de segurança (FS) do conjunto é o menor de todos.")
    mg = f.media_g - lim
    doc.eq(rf"g(\mu) = FS(\mu) - 1 = {_v(f.media_g)} - 1 = {_v(mg)}" if fs else rf"g(\mu) = {_v(mg)}")

    doc.h(2, "Passo 2: método de primeira ordem pela média (FOSM)")
    doc.p("A função é trocada por uma reta que a tangencia no ponto das médias. As derivadas são calculadas numericamente, com um pequeno acréscimo e um pequeno decréscimo em cada variável.")
    pc = lambda v: num(100 * v, 1) + "%"
    doc.tab(["Variável", "Derivada de g", "Desvio padrão (σ)", "Derivada vezes σ", "Parcela na variância"], [[c.rotulo(k), num(f.gradiente[k], 5 if abs(f.gradiente[k]) < 1 else 3), num(c.base[k].desvio, 3), num(f.gradiente[k] * c.base[k].desvio, 4), pc(f.contribuicao[k])] for k in c.aleatorias],
            "Derivadas no ponto das médias", "A parcela pode ser negativa ou passar de 100% quando há correlação." if c.correlacao else None, larguras=[5.5, 2.6, 2.6, 2.8, 2.5])
    doc.p("O desvio padrão de g combina as derivadas, os desvios padrão e as correlações:")
    if c.correlacao:
        doc.eq(r"\sigma_g^2 = \sum_i \sum_j \rho_{ij}\,\left(\frac{\partial g}{\partial x_i}\sigma_i\right)\left(\frac{\partial g}{\partial x_j}\sigma_j\right)")
    else:
        doc.eq(r"\sigma_g^2 = \sum_i \left(\frac{\partial g}{\partial x_i}\sigma_i\right)^2")
    doc.eq(rf"\sigma_g = {_v(f.desvio_g)} \qquad \beta = \frac{{\mu_g}}{{\sigma_g}} = \frac{{{_v(mg)}}}{{{_v(f.desvio_g)}}} = {t(f.beta, 3)} \qquad p_f = \Phi({t(-f.beta, 3)}) = {_cientifico(f.pf)}")
    doc.p(f"O custo é de 2n + 1 = {f.n_avaliacoes} avaliações da função, com n = {n}.")

    doc.h(2, "Passo 3: método das estimativas pontuais de Rosenblueth (PEM)")
    if pe is None:
        doc.p("O método não foi calculado. " + r["pem"].aviso)
    else:
        doc.p(f"A função é calculada em todas as combinações de média mais um desvio padrão (+) e média menos um desvio padrão (-) (Rosenblueth, 1975). Com n = {n}, são 2 elevado a {n}, ou {2 ** n}, pontos. O peso de cada ponto é:")
        doc.eq(r"P = \frac{1}{2^n}\left(1 + \sum_{i<j} s_i\,s_j\,\rho_{ij}\right)")
        doc.p("Os sinais s valem 1 ou -1. Sem correlação, todos os pesos são iguais.")
        mx = 16
        md, ds = c.problema.nataf.medias, c.problema.nataf.desvios
        lin = [[str(i + 1), " ".join("+" if q > 0 else "-" for q in (x - md) / ds), num(w, 4), num(v, 3)] for i, (x, w, v) in enumerate(zip(pe.pontos[:mx], pe.pesos, pe.valores_g))]
        doc.tab(["Ponto", "Sinais, na ordem das variáveis", "Peso (P)", "Fator de segurança (FS)" if fs else "g"], lin, "Pontos do método das estimativas pontuais",
                "Ordem das variáveis: " + ", ".join(c.simbolo(k) for k in c.aleatorias) + "." + (f" São mostrados os {mx} primeiros de {2 ** n} pontos." if 2 ** n > mx else ""), larguras=[2, 7, 3, 4])
        mp = pe.media_g - lim
        doc.p("A média e o desvio padrão de g saem da soma ponderada:")
        doc.eq(rf"\mu_g = \sum P\,g = {_v(mp)} \qquad \sigma_g = \sqrt{{\sum P\,(g - \mu_g)^2}} = {_v(pe.desvio_g)}")
        doc.eq(rf"\beta = \frac{{{_v(mp)}}}{{{_v(pe.desvio_g)}}} = {t(pe.beta, 3)} \qquad p_f = {_cientifico(pe.pf)}")

    doc.h(2, "Passo 4: método avançado de primeira ordem (FORM)")
    doc.p("O método troca a função por uma reta no ponto de projeto, e não no ponto das médias (Hasofer; Lind, 1974). Primeiro, cada variável é escrita em função de uma normal padrão z:")
    tipos = {c.base[k].tipo for k in c.aleatorias}
    if "normal" in tipos:
        doc.eq(r"\mathrm{Normal:}\quad x = \mu + \sigma\,z")
    if "lognormal" in tipos:
        doc.eq(r"\mathrm{Lognormal:}\quad x = e^{\lambda + \zeta z} \qquad \zeta = \sqrt{\ln(1 + CV^2)} \qquad \lambda = \ln\mu - \frac{\zeta^2}{2}")
    if tipos - {"normal", "lognormal"}:
        doc.eq(r"\mathrm{Demais:}\quad x = F^{-1}[\Phi(z)]")
    if c.correlacao:
        (a, b), _ = next(iter(c.correlacao.items()))
        i, j = c.aleatorias.index(a), c.aleatorias.index(b)
        r0 = c.problema.nataf.R0[i, j]
        doc.p(f"As variáveis correlacionadas são separadas em normais independentes u pela transformação de Nataf e pela decomposição de Cholesky (Liu; Der Kiureghian, 1986). Para o par {c.rotulo(a)} e {c.rotulo(b)}, a correlação equivalente é ρ0 = {num(r0, 3)}. Em geral:")
        doc.eq(r"\mathbf{z} = \mathbf{L}\,\mathbf{u} \qquad \mathbf{L}\,\mathbf{L}^T = \mathbf{R}_0")
    else:
        doc.p("Como as variáveis são independentes, u = z.")
    if fo is None:
        doc.p("O algoritmo não convergiu, e o ponto de projeto não foi encontrado.")
    else:
        doc.p("O ponto de projeto é achado pelo algoritmo de Hasofer-Lind-Rackwitz-Fiessler (HL-RF) (Rackwitz; Fiessler, 1978). A cada iteração, a função é trocada por uma reta no ponto atual, e o novo ponto é o mais próximo da origem sobre essa reta:")
        doc.eq(r"\mathbf{u}_{k+1} = \frac{\nabla g(\mathbf{u}_k)\cdot\mathbf{u}_k - g(\mathbf{u}_k)}{|\nabla g(\mathbf{u}_k)|^2}\;\nabla g(\mathbf{u}_k)")
        if fo.algoritmo == "ihlrf":
            doc.p("Foi usada a versão melhorada do algoritmo (iHL-RF), que reduz o passo quando ele piora a solução.")
        G0, gr, u1, partiu = float(fo.historico_G[0]), fo.historico_grad[0], fo.historico_u[1] if len(fo.historico_u) > 1 else fo.u_estrela, not np.any(fo.historico_u[0])
        if partiu:
            vet = lambda q: "(" + r";\ ".join(_v(x) for x in q) + ")"
            doc.p("**Primeira iteração por extenso.** O ponto de partida é a origem, u = 0. A função e as derivadas em relação a u valem:")
            doc.eq(rf"g(\mathbf{{u}}_0) = {_v(G0)} \qquad |\nabla g|^2 = {_v(float(gr @ gr))}")
            if n <= 4:
                doc.eq(rf"\nabla g = {vet(gr)}")
                if fo.algoritmo == "hlrf":
                    doc.eq(rf"\mathbf{{u}}_1 = \frac{{0 - ({_v(G0)})}}{{{_v(float(gr @ gr))}}}\,\nabla g = {vet(u1)}")
        cab, lin = tabela_iteracoes(c)
        if len(cab) > 9:  # tabela larga demais para a folha: fica só o essencial
            cab, lin = [cab[0], *cab[-2:]], [[x[0], *x[-2:]] for x in lin]
        doc.tab(cab, lin, "Iterações até o ponto de projeto", "As variáveis estão nas unidades de entrada." if len(cab) > 3 else None)
        doc.img(figura(c, "convergencia"), "Distância da origem a cada ponto visitado")
        if c.par:
            doc.img(figura(c, "plano"), "Superfície de falha e ponto de projeto no espaço normal padrão" + (f", corte em {c.simbolo(c.par[0])} e {c.simbolo(c.par[1])}" if n > 2 else ""))
            doc.p("A área sombreada é a região de falha. O círculo tracejado toca a superfície de falha no ponto de projeto, e o seu raio é o índice de confiabilidade (β)." if n == 2 else
                  "A figura é um corte que passa pelo ponto de projeto, com as outras variáveis fixas nele. O raio do círculo é a parte do índice de confiabilidade (β) que cabe às duas variáveis mostradas.")
        doc.tab(["Variável", "Média", "Ponto de projeto (x*)", "Ponto de projeto (u*)"], [[c.rotulo(k), num(c.base[k].media, 3), num(fo.x_estrela[k], 3), num(u, 4)] for k, u in zip(c.aleatorias, fo.u_estrela)], "Ponto de projeto", larguras=[6.5, 3, 3.3, 3.2])
        if n <= 6:
            doc.eq(rf"\beta = |\mathbf{{u}}^*| = \sqrt{{{' + '.join(f'({t(u, 3)})^2' for u in fo.u_estrela)}}} = {t(abs(fo.beta), 3)}")
        if fo.beta < 0:
            doc.p(f"O sinal é negativo, β = {num(fo.beta, 3)}, porque o ponto das medianas já está na região de falha.")
        doc.eq(rf"p_f = \Phi({t(-fo.beta, 3)}) = {_cientifico(fo.pf)}")
        doc.p(f"O método gastou {num(r['form'].n_avaliacoes, 0)} avaliações da função" + (", incluídas as tentativas que não convergiram." if any("não convergiu" in a or "refeita" in a for a in c.avisos) else "."))

    doc.h(2, "Passo 5: simulação de Monte Carlo, a referência")
    mc = r.monte_carlo
    doc.p("Sorteiam-se combinações das variáveis e conta-se a fração que falha. A precisão é medida pelo coeficiente de variação (CV) da estimativa (Zhang, [20--]):")
    doc.eq(rf"\hat{{p}}_f = \frac{{n_{{falhas}}}}{{N}} = \frac{{{t(mc.n_falhas, 0)}}}{{{t(mc.n_simulacoes, 0)}}} = {_cientifico(mc.pf)}")
    if mc.n_falhas:
        doc.eq(rf"CV(\hat{{p}}_f) = \sqrt{{\frac{{1 - \hat{{p}}_f}}{{N\,\hat{{p}}_f}}}} = {t(mc.cv_pf, 3)}")
    if ref is not mc:
        doc.p("As falhas são raras demais para a contagem direta. A referência passa a ser a **amostragem por importância** (Melchers; Beck, 2018): os sorteios são centrados no ponto de projeto (u*), e cada falha recebe um peso (w) que corrige essa mudança.")
        doc.eq(r"\hat{p}_f = \frac{1}{N}\sum I(g < 0)\,w \qquad w = \exp\left(-\mathbf{u}\cdot\mathbf{u}^* + \frac{1}{2}|\mathbf{u}^*|^2\right)")
        if c.verificacao == CONJUNTO:
            doc.p("No conjunto de verificações, há um centro para cada modo de falha, e o peso usa a média das densidades.")
        doc.eq(rf"\hat{{p}}_f = {_cientifico(ref.pf)} \qquad N = {t(ref.n_simulacoes, 0)} \qquad CV(\hat{{p}}_f) = {t(ref.cv_pf, 3)}")
    if 0 < ref.pf < 1:
        doc.eq(rf"\beta = -\Phi^{{-1}}(\hat{{p}}_f) = {t(ref.beta, 3)}")
        doc.p(f"O intervalo de confiança de 95% do índice de confiabilidade (β) vai de {num(r.ic_beta[0], 3)} a {num(r.ic_beta[1], 3)}.")
        doc.p(f"A referência usa mais simulações que o necessário para ter precisão alta. Para um coeficiente de variação (CV) de 10% na probabilidade de falha (pf), bastariam {num(n_minimo(c), 0)} simulações diretas.")

    # ------------------------------------------------------------ comparação
    doc.h(1, "Comparação dos métodos")
    doc.p("O erro de cada método é a diferença para a referência. O método é chamado de suficiente quando a diferença no índice de confiabilidade (β) não passa do valor aceito.")
    doc.tab(["Método", "Índice de confiabilidade (β)", "Probabilidade de falha (pf)", "Erro no β", "Erro na pf", "Avaliações", "Situação"],
            [[CURTOS[x.chave] if nome_metodo(c, x) != "Amostragem por importância" else "Importância", num(x.beta, 3) if x.beta is not None and np.isfinite(x.beta) else "–", pf_texto(x.pf), sinal(x.erro_beta), erro_pf_texto(x.erro_pf), num(x.n_avaliacoes, 0), situacao(x)] for x in r.linhas],
            "Resultados dos quatro métodos", "Diferença positiva no índice de confiabilidade (β) é contra a segurança.", larguras=[2.1, 2.5, 2.9, 1.6, 2.5, 2, 2.3])
    doc.img(figura(c, "comparacao"), "Índice de confiabilidade (β) e número de avaliações de cada método")
    doc.p("A faixa azul é a diferença aceita em torno da referência. O traço vertical na barra da simulação marca o mínimo de simulações para um erro padrão de 10% na probabilidade de falha (pf).")
    q = parcelas(c)
    if q:
        doc.p("O erro do método de primeira ordem pela média (FOSM) é separado em três parcelas. Para isso, o método avançado (FORM) é repetido com todas as variáveis normais, com as mesmas médias e desvios padrão.")
        doc.tab(["Origem", "Efeito no índice de confiabilidade (β)"], q, "Origem do erro do método de primeira ordem pela média (FOSM)", larguras=[11, 5])
    cur = tabela_curso(c)
    if cur:
        doc.p(f"O problema é um exemplo do {cur['fonte']}. A tabela compara o índice de confiabilidade (β) do slide, o valor conferido e o deste cálculo. {cur['nota']}")
        doc.tab(["Método", "Slide", "Valor conferido", "Este cálculo"], cur["linhas"], "Conferência com o curso", fonte="Zhang ([20--]) e cálculo do programa")

    if fo is not None:
        doc.h(1, "Fatores de sensibilidade")
        doc.p("O vetor α aponta da origem para o ponto de projeto. O quadrado de cada componente é a parcela da incerteza que vem de cada variável, e a soma dá 1:")
        doc.eq(r"\alpha_i = \frac{u_i^*}{\beta} \qquad \sum_i \alpha_i^2 = 1")
        if c.correlacao:
            doc.p("Com variáveis correlacionadas, α² depende da ordem em que elas são separadas. O vetor de importância γ corrige isso (Der Kiureghian, 2005), e é ele que aparece no gráfico.")
        doc.tab(["Variável", "Papel", "α²", *(["γ²"] if c.correlacao else []), "Parcela pelo FOSM"], tabela_sensibilidade(c), "Parcela da incerteza de cada variável", larguras=[6, 3, 2.2, *([2.2] if c.correlacao else []), 2.8])
        doc.img(figura(c, "pesos"), "Parcela da incerteza de cada variável")

    doc.h(1, "Falta de invariância do método de primeira ordem pela média")
    doc.p("A mesma falha pode ser escrita de vários modos. Falhar quando R - S é negativo é o mesmo que falhar quando R/S - 1 é negativo. Um método coerente deve dar o mesmo índice de confiabilidade (β) nos dois casos (Hasofer; Lind, 1974).")
    d = c.demo_vars
    doc.p("Exemplo com " + " e ".join(f"{a} {'lognormal' if v.tipo == 'lognormal' else v.tipo} de média {num(v.media)} e desvio padrão {num(v.desvio)}" for a, v in d.items()) + ":")
    doc.eq(rf"g = R - S:\quad \beta = \frac{{\mu_R - \mu_S}}{{\sqrt{{\sigma_R^2 + \sigma_S^2}}}} = {t(c.demo[0].fosm, 3)}")
    doc.eq(rf"g = \frac{{R}}{{S}} - 1:\quad \beta = \frac{{\mu_R/\mu_S - 1}}{{(\mu_R/\mu_S)\sqrt{{CV_R^2 + CV_S^2}}}} = {t(c.demo[1].fosm, 3)}")
    cabf = ["Forma da função", "FOSM", "PEM", "FORM"]
    doc.tab(cabf, tabela_formas(c.demo), "Índice de confiabilidade (β) da mesma falha escrita de três modos", f"O valor exato, por integração numérica, é {num(c.demo_beta, 3)}.", larguras=[6, 3, 3, 3])
    doc.img(figura(c, "invariancia"), "Índice de confiabilidade (β) conforme a forma da função")
    doc.p(texto_invariancia(c.demo) + " O método avançado (FORM) só depende da superfície de falha, que não muda com a escrita.")
    if c.formas:
        doc.p("O mesmo teste no problema deste relatório:")
        doc.tab(cabf, tabela_formas(c.formas), "Índice de confiabilidade (β) deste problema escrito de três modos", larguras=[6, 3, 3, 3])
        doc.p(texto_invariancia(c.formas))

    if fo is not None:
        doc.h(1, "Ponto de projeto como fatores parciais")
        doc.p("O fator parcial de cada variável é o valor no ponto de projeto dividido pelo valor nominal (Zhang, [20--]):")
        doc.eq(r"\gamma_i = \frac{x_i^*}{x_{n,i}}")
        if any(x.tangente for x in c.fatores):
            doc.p("Nos ângulos de atrito, o fator é aplicado à tangente, como é usual em normas geotécnicas.")
        fa = c.fatores[0]
        if not fa.tangente and fa.fator > 0:
            doc.p(f"Exemplo para {c.rotulo(fa.nome)}:")
            doc.eq(rf"\gamma = \frac{{{_v(fa.projeto)}}}{{{_v(fa.nominal)}}} = {t(fa.fator, 3)}")
        doc.tab(["Variável", "Papel", "Valor nominal", "Valor no ponto de projeto", "Fator (multiplica)", "Fator (divide a resistência)"], tabela_fatores(c), "Fatores parciais", larguras=[4, 2.4, 2.4, 2.6, 2.3, 2.3])
        for x in nota_fatores(c):
            doc.p(x)

    doc.h(1, "Limitações")
    doc.lista(c.avisos + ([] if cur else list(m.limitacoes)) + ["A conclusão sobre qual método é suficiente vale para este problema e para estes dados. Outra função ou outra dispersão pode mudar o resultado.",
                                               "Todos os métodos usam as mesmas distribuições. Se elas não representam o terreno, todos erram juntos, inclusive a referência.",
                                               "Os fatores parciais são deste projeto. Fatores de norma exigem calibração com muitos casos."])
    doc.h(1, "Conclusão")
    for x in concl:
        doc.p(x)
    doc.refs = [REFS[k] for k in usadas]
    return doc
