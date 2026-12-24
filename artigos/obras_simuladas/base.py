"""Peças comuns dos cinco artigos: abertura, termos, referências, tabelas e números em português."""
from __future__ import annotations

import math

from apps.comum.formato import num as _num
from relatorio import documento as RD



def num(v, casas=2):
    """Número em português, com sinal de menos tipográfico."""
    x = _num(float(v), casas)
    return "−" + x[1:] if x.startswith("-") else x


FONTE = "elaborada pelo autor (2026)"
AUTOR = "Victor Lacerda"
ABNT = "ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS."
MESES = "Acesso em: 24 dez. 2026."
REFS = {
    "zhang": "ZHANG, J. **Probability analysis in civil engineering**. Shanghai: Tongji University, [20--]. Curso on-line, capítulos 1 a 12. Disponível em: https://www.icourse163.org/en/mooc/course/TONGJI1-1458231167. Acesso em: 21 dez. 2026.",
    "melchers": "MELCHERS, R. E.; BECK, A. T. **Structural reliability analysis and prediction**. 3. ed. Hoboken: Wiley, 2018.",
    "liu": "LIU, P.-L.; DER KIUREGHIAN, A. Multivariate distribution models with prescribed marginals and covariances. **Probabilistic Engineering Mechanics**, v. 1, n. 2, p. 105-112, 1986.",
    "hasofer": "HASOFER, A. M.; LIND, N. C. Exact and invariant second-moment code format. **Journal of the Engineering Mechanics Division**, New York, v. 100, n. EM1, p. 111-121, 1974.",
    "rackwitz": "RACKWITZ, R.; FIESSLER, B. Structural reliability under combined random load sequences. **Computers & Structures**, v. 9, n. 5, p. 489-494, 1978.",
    "rosenblueth": "ROSENBLUETH, E. Point estimates for probability moments. **Proceedings of the National Academy of Sciences**, v. 72, n. 10, p. 3812-3814, 1975.",
    "bucher": "BUCHER, C. G.; BOURGUND, U. A fast and efficient response surface approach for structural reliability problems. **Structural Safety**, v. 7, n. 1, p. 57-66, 1990.",
    "ditlevsen": "DITLEVSEN, O. Narrow reliability bounds for structural systems. **Journal of Structural Mechanics**, v. 7, n. 4, p. 453-472, 1979.",
    "whitman": "WHITMAN, R. V. Evaluating calculated risk in geotechnical engineering. **Journal of Geotechnical Engineering**, New York, v. 110, n. 2, p. 145-188, 1984.",
    "en1990": "EUROPEAN COMMITTEE FOR STANDARDIZATION. **EN 1990**: Eurocode: basis of structural design. Brussels: CEN, 2002.",
    "en1997": "EUROPEAN COMMITTEE FOR STANDARDIZATION. **EN 1997-1**: Eurocode 7: geotechnical design: part 1: general rules. Brussels: CEN, 2004.",
    "jones": "JONES, A. L.; KRAMER, S. L.; ARDUINO, P. **Estimation of uncertainty in geotechnical properties for performance-based earthquake engineering**. Berkeley: Pacific Earthquake Engineering Research Center, 2002. (PEER Report 2002/16).",
    "nbr6122": f"{ABNT} **NBR 6122**: projeto e execução de fundações. Rio de Janeiro: ABNT, 2022.",
    "nbr11682": f"{ABNT} **NBR 11682**: estabilidade de encostas. Rio de Janeiro: ABNT, 2009.",
    "nbr6118": f"{ABNT} **NBR 6118**: projeto de estruturas de concreto. Rio de Janeiro: ABNT, 2023.",
    "vesic": "VESIĆ, A. S. Analysis of ultimate loads of shallow foundations. **Journal of the Soil Mechanics and Foundations Division**, New York, v. 99, n. SM1, p. 45-73, 1973.",
    "terzaghi": "TERZAGHI, K. **Theoretical soil mechanics**. New York: Wiley, 1943.",
    "meyerhof": "MEYERHOF, G. G. Some recent research on the bearing capacity of foundations. **Canadian Geotechnical Journal**, v. 1, n. 1, p. 16-26, 1963.",
    "rankine": "RANKINE, W. J. M. On the stability of loose earth. **Philosophical Transactions of the Royal Society of London**, v. 147, p. 9-27, 1857.",
    "aoki75": "AOKI, N.; VELLOSO, D. A. An approximate method to estimate the bearing capacity of piles. In: CONGRESSO PANAMERICANO DE MECÂNICA DOS SOLOS E ENGENHARIA DE FUNDAÇÕES, 5., 1975, Buenos Aires. **Anais** [...]. Buenos Aires: [s. n.], 1975.",
    "aoki02": "AOKI, N. Probabilidade de falha e carga admissível de fundação por estacas. **Revista Militar de Ciência e Tecnologia**, v. 19, n. 3, p. 48-64, 2002.",
    "decourt": "DÉCOURT, L.; QUARESMA, A. R. Capacidade de carga de estacas a partir de valores de SPT. In: CONGRESSO BRASILEIRO DE MECÂNICA DOS SOLOS E ENGENHARIA DE FUNDAÇÕES, 6., 1978, Rio de Janeiro. **Anais** [...]. Rio de Janeiro: [s. n.], 1978.",
    "teixeira": "TEIXEIRA, A. H. Projeto e execução de fundações. In: SEMINÁRIO DE ENGENHARIA DE FUNDAÇÕES ESPECIAIS E GEOTECNIA, 3., 1996, São Paulo. **Anais** [...]. São Paulo: [s. n.], 1996.",
    "barros": "BARROS, R. et al. Determinação do índice de confiabilidade e da probabilidade de ruína de fundações em estacas: estudo de caso. In: JORNADAS SUL-AMERICANAS DE ENGENHARIA ESTRUTURAL, 34., 2010, San Juan. **Anais** [...]. San Juan: [s. n.], 2010.",
    "batista": "BATISTA, S. H.; RUBATINO, F. S.; DUARTE, L. N. Probabilidade de ruína: aplicação dos métodos de Aoki e Monte Carlo. In: CONGRESSO BRASILEIRO DE MECÂNICA DOS SOLOS E ENGENHARIA GEOTÉCNICA, 20., 2022, Campinas. **Anais** [...]. [S. l.: s. n.], 2022. DOI: https://doi.org/10.4322/cobramseg.2022.0328.",
    "geo135": "GEOTECNIA. Lisboa: Sociedade Portuguesa de Geotecnia, n. 135, nov. 2015. p. 89-113.",
    "ufpr": "UNIVERSIDADE FEDERAL DO PARANÁ. Grupo de Estudos em Geotecnia. **Fórmulas dinâmicas**: aula 7. Curitiba: UFPR, 2019. Disponível em: https://gegeo.ufpr.br/wp-content/uploads/2024/09/aula7.pdf. Acesso em: 21 dez. 2026.",
    "bishop": "BISHOP, A. W. The use of the slip circle in the stability analysis of slopes. **Géotechnique**, v. 5, n. 1, p. 7-17, 1955.",
    "spencer": "SPENCER, E. A method of analysis of the stability of embankments assuming parallel inter-slice forces. **Géotechnique**, v. 17, n. 1, p. 11-26, 1967.",
    "app": f"LACERDA, V. **probability**: confiabilidade em geotecnia e fundações. [S. l.]: GitHub, 2026. Disponível em: https://github.com/victortlacerda/probability. {MESES}",
    "appcortina": f"LACERDA, V. **cortina-e-muro**. [S. l.]: GitHub, 2026. Disponível em: https://github.com/victortlacerda/cortina-e-muro. {MESES}",
}
TERMOS = {
    "FS": ("Fator de segurança (FS)", "resistência dividida por solicitação; a ruptura ocorre com FS menor que 1"),
    "pf": ("Probabilidade de falha (pf)", "chance de o FS real ficar abaixo de 1, dadas as incertezas informadas"),
    "beta": ("Índice de confiabilidade (β)", "distância até a ruptura, em desvios padrão; quanto maior, menor a pf"),
    "CV": ("Coeficiente de variação (CV)", "desvio padrão dividido pela média; mede a incerteza de uma variável"),
    "alfa": ("Fator de sensibilidade (α²)", "parcela da incerteza total que vem de cada variável no ponto de projeto"),
    "PP": ("Ponto de projeto", "combinação de valores mais provável entre as que causam ruptura"),
    "M": ("Fator de modelo (M)", "resistência medida dividida pela calculada; representa o erro do método de cálculo"),
    "FOSM": ("Método de primeira ordem e segundo momento (FOSM)", "aproxima o FS por um plano nos valores médios e usa só médias e desvios"),
    "PEM": ("Método das estimativas pontuais (PEM)", "calcula o FS em todas as combinações de média mais ou menos um desvio padrão"),
    "FORM": ("Método de confiabilidade de primeira ordem (FORM)", "procura o ponto de projeto e mede a distância até ele"),
    "MC": ("Simulação de Monte Carlo", "sorteia milhares de obras possíveis e conta as que rompem"),
    "IS": ("Amostragem por importância", "Monte Carlo com sorteios concentrados perto da ruptura e corrigidos por pesos; serve para pf muito baixa"),
    "RSM": ("Método da superfície de resposta (RSM)", "troca o cálculo por um polinômio ajustado a poucos resultados"),
    "CCD": ("Planejamento composto central (CCD)", "escolha dos pontos de cálculo: o centro, os vértices e pontos sobre os eixos"),
    "SPT": ("Sondagem de simples reconhecimento (SPT)", "ensaio de campo que dá o índice N, número de golpes para cravar 30 cm do amostrador"),
    "NA": ("Nível d'água (NA)", "cota em que o solo fica saturado"),
}
METODO_BASICO = ("zhang", "melchers", "hasofer", "rackwitz", "rosenblueth", "liu", "bucher", "whitman", "en1990", "app")


class Artigo(RD.Documento):
    """Documento no formato de artigo da NBR 6022, com fonte padrão do autor."""

    def __init__(self, titulo, sub, en, resumo, abstract, palavras, keywords, refs):
        super().__init__(titulo, sub, {"autor": AUTOR, "ano": "2026"})
        self.resumo, self.palavras = resumo, palavras
        self.artigo = {"titulo_en": en, "abstract": abstract, "keywords": keywords}
        self.refs = [REFS[k] for k in dict.fromkeys((*METODO_BASICO, *refs))]

    def tab(self, cab, linhas, titulo, nota=None, fonte=FONTE, larguras=None):
        super().tab(cab, linhas, titulo, nota, fonte, larguras)

    def img(self, png, legenda, fonte=FONTE):
        super().img(png, legenda, fonte)

    def ps(self, *ts):
        for t in ts:
            self.p(t)


def t(v, c=2):
    """Número para dentro da equação."""
    return _num(float(v), c).replace(",", "{,}").replace(".", r"\,")


def pct(p):
    """Probabilidade em porcentagem, com algarismos que dizem algo."""
    p = float(p)
    x = 100 * p
    if x >= 10:
        return f"{num(x, 0)}%"
    if x >= 1:
        return f"{num(x, 1)}%"
    if x >= .01:
        return f"{num(x, 1 - math.floor(math.log10(x)))}%"
    if p < 1e-12:
        return "menor que 1 em 1 trilhão"
    n = float(f"{1 / p:.1e}")
    if n < 1e6:
        return f"1 em {num(n, 0)}"
    return f"1 em {num(n / 1e6, 1 if n < 1e8 else 0)} milhões" if n < 1e9 else f"1 em {num(n / 1e9, 1 if n < 1e11 else 0)} bilhões"


def reais(v):
    return f"R$ {num(v, 0)}"


def termos(d, chaves, titulo="Termos e siglas usados neste artigo"):
    d.p("Os termos de confiabilidade aparecem com frequência no texto. A tabela a seguir explica cada um.")
    d.tab(["Termo", "O que é"], [[f"**{TERMOS[k][0]}**", TERMOS[k][1]] for k in chaves], titulo, larguras=[4.6, 9])


def ferramentas(d, linhas):
    d.tab(["Fase", "Ferramenta do projeto", "Uso nesta obra"], linhas, "Ferramentas do projeto e onde cada uma entrou", larguras=[1.2, 5, 8])


def tab_metodos(d, comp, titulo, nota=None):
    ls = [[l.metodo.replace("FOSM", "Primeira ordem e segundo momento (FOSM)").replace("PEM (Rosenblueth)", "Estimativas pontuais (PEM)").replace("FORM", "Primeira ordem (FORM)"), num(l.beta), pct(l.pf), num(l.n_avaliacoes, 0),
           "referência" if l.erro_beta is None else ("+" if l.erro_beta > 0 else "−" if l.erro_beta < 0 else "") + num(abs(l.erro_beta))] for l in comp.linhas]
    d.tab(["Método", "β", "pf", "Cálculos do FS", "Erro em β"], ls, titulo, nota, larguras=[6, 1.6, 3.2, 2.4, 2])


def tab_variaveis(d, vs, rot, titulo, nota=None):
    nomes = {"normal": "Normal", "lognormal": "Lognormal", "gumbel": "Gumbel", "beta": "Beta"}
    d.tab(["Variável", "Distribuição", "Média", "CV", "Origem"], [[r, nomes[vs[k].tipo], num(vs[k].media, c), num(vs[k].cv), o] for k, (r, c, o) in rot.items()], titulo, nota, larguras=[5.2, 2.2, 1.7, 1.3, 5])


def tab_inverso(d, v, rot, casas, titulo, extra=None):
    ls = []
    for a, r in v["alvos"].items():
        x = r["raiz"].adotado
        c = r["conferencia"]
        ls.append([num(a), num(x, casas) if x else "não atinge", num(c.beta) if c else "–", pct(c.pf) if c else "–"])
    d.tab(["β exigido", rot, "β por simulação", "pf por simulação"], ls, titulo, extra)


def metodo_comum(d, limite):
    """Seção de método igual nos cinco artigos, com a função de falha de cada obra."""
    d.p("A falha é definida pela função de desempenho g, negativa quando a obra rompe:")
    d.eq(limite)
    d.p("Cada incerteza vira uma variável aleatória. As variáveis correlacionadas são levadas ao espaço normal padrão pela transformação de Nataf (Liu; Der Kiureghian, 1986). No método de confiabilidade de primeira ordem (FORM), o índice de confiabilidade (β) é a menor distância da origem à ruptura "
        "(Hasofer; Lind, 1974), achada pelo algoritmo de Rackwitz e Fiessler (1978):")
    d.eq(r"\beta = \min\sqrt{\mathbf{u}^T\mathbf{u}} \quad \mathrm{com} \quad g(\mathbf{u}) = 0, \qquad p_f \approx \Phi(-\beta)")
    d.p("A probabilidade de falha (pf) é conferida por simulação de Monte Carlo ou, quando é muito baixa, por amostragem por importância (Melchers; Beck, 2018). Entram na comparação dois métodos mais simples: o de primeira ordem e segundo momento (FOSM) e o das estimativas pontuais (PEM), de Rosenblueth (1975). "
        "Como referência de projeto, o texto usa três alvos: β de 2,33 e 3,09, que equivalem a pf de 1% e 0,1%, a faixa que Whitman (1984) associa a fundações, e β de 3,80, valor do Eurocódigo EN 1990 para consequência média e 50 anos (CEN, 2002).")
    d.p("As contas foram feitas com o conjunto de ferramentas do repositório probability (Lacerda, 2026), desenvolvido a partir do curso de Zhang ([20--]). A superfície de resposta segue a ideia de Bucher e Bourgund (1990), com o polinômio completo.")
