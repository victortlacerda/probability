"""Exemplos resolvidos dos capítulos 4, 5 e 9 do curso de Zhang, escritos como fórmula (Fase 5).

Cada :class:`Exemplo` traz a função de desempenho no formato de :class:`nucleo.Formula`, as variáveis em média e desvio
padrão, como no curso, o valor do slide e o valor conferido na Fase 0. Falha quando a fórmula dá menos que ``limite``.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from nucleo import Formula, Problema, Variavel

HANSEN = """t = tan(rad(phi))
Nq = exp(pi * t) * tan(rad(45 + phi / 2))^2
Nc = (Nq - 1) / t
Ng = 1.8 * (Nq - 1) * t
qu = 0.5 * gama * B * Ng + c * Nc + gama * Df * Nq
"""


@dataclass(frozen=True)
class Exemplo:
    chave: str
    nome: str
    fonte: str
    texto: str
    formula: str
    variaveis: dict                 # nome -> (tipo, média, desvio)
    fixos: dict = field(default_factory=dict)
    correlacao: dict = field(default_factory=dict)
    rotulos: dict = field(default_factory=dict)     # nome -> (descrição, unidade)
    nominais: dict = field(default_factory=dict)
    limite: float = 0.0
    slide: dict = field(default_factory=dict)       # método -> β publicado
    conferido: dict = field(default_factory=dict)   # método -> β correto
    nota: str = ""

    def g(self, **v):
        """Função de desempenho com as constantes já preenchidas."""
        return Formula(self.formula)(**self.fixos, **v)

    def problema(self, **trocas) -> Problema:
        """Problema pronto para :func:`nucleo.comparar`. ``trocas`` substitui variáveis."""
        var = {k: Variavel(t, m, desvio=s) for k, (t, m, s) in self.variaveis.items()}
        return Problema(self.g, {**var, **trocas}, self.correlacao or None, self.limite)


_C, _PHI = ("Coesão", "kPa"), ("Ângulo de atrito", "graus")
_GEO = {"B": ("Largura da sapata", "m"), "Df": ("Embutimento", "m"), "gama": ("Peso específico do solo", "kN/m³"), "q": ("Tensão aplicada", "kPa")}
_EST = {"RS": ("Resistência lateral", "kN"), "RT": ("Resistência de ponta", "kN"), "QL": ("Carga variável", "kN"), "QD": ("Carga permanente", "kN")}
_CP = {"c": ("normal", 8, 2), "phi": ("normal", 30, 3)}
_FIX = {"B": 2.0, "Df": .5, "gama": 20.0, "q": 500.0}

EXEMPLOS = {e.chave: e for e in (
    Exemplo("cap4_1_pilar", "4.1 Pilar com três cargas", "curso, seção 4.1", "Resistência contra a soma de três cargas normais. A função é linear, e por isso todos os métodos acertam.",
            "R - (D + L + W)", {"R": ("normal", 21.15, 3.1725), "D": ("normal", 4.2, .3), "L": ("normal", 6.5, .8), "W": ("normal", 3.4, .7)},
            rotulos={"R": ("Resistência", ""), "D": ("Carga permanente", ""), "L": ("Sobrecarga", ""), "W": ("Carga de vento", "")},
            conferido={"fosm": 2.0987}, nota="O slide dá só a probabilidade de falha (pf), de 0,018, que corresponde a este β."),
    Exemplo("cap4_1_correlacionado", "4.1 Função linear correlacionada", "curso, seção 4.1", "Duas normais com correlação de -0,5. Também é linear.",
            "x1 - 4 * x2", {"x1": ("normal", 10, 2), "x2": ("normal", 2, 2)}, correlacao={("x1", "x2"): -.5}, conferido={"fosm": .2182},
            nota="O slide dá só a probabilidade de falha (pf), de 0,41, que corresponde a este β."),
    Exemplo("cap4_2_polinomio", "4.2 Polinômio de segundo grau", "curso, seção 4.2", "A função é curva, e o método de primeira ordem pela média (FOSM) já depende de onde é feita a reta.",
            "x1 * x2 + x1^2", {"x1": ("normal", 1, 1), "x2": ("normal", 2, 2)}, correlacao={("x1", "x2"): -.5}, slide={"fosm": 1.134}, conferido={"fosm": .866},
            nota="O slide calcula a derivada em x1 como 3. O correto é μ2 + 2μ1 = 4."),
    Exemplo("cap4_sapata", "4.2 e 4.3 Sapata com coesão e atrito", "curso, seções 4.2 e 4.3",
            "Capacidade de carga de sapata com fatores de Brinch Hansen, resolvida no curso pelo método de primeira ordem pela média (FOSM) e pelas estimativas pontuais (PEM).",
            HANSEN + "qu / q", _CP, _FIX, {("c", "phi"): -.4}, {"c": _C, "phi": _PHI, **_GEO}, limite=1.0, slide={"fosm": .964, "pem": 1.232}, conferido={"fosm": 1.041, "pem": 1.211},
            nota="No método de primeira ordem pela média (FOSM), o slide usa derivada com passo de 1 kPa e 1 grau; com a derivada exata, β = 1,041. "
                 "Nas estimativas pontuais (PEM), o slide errou qu em c = 6 e φ = 27°: 517,20 no lugar de 499,41 kPa."),
    Exemplo("cap5_1_R_S", "5.1 Resistência e solicitação", "curso, seção 5.1", "O exemplo da falta de invariância: a mesma falha escrita de três modos.", "R - S",
            {"R": ("lognormal", 500, 150), "S": ("lognormal", 350, 87.5)}, rotulos={"R": ("Resistência", "kN"), "S": ("Solicitação", "kN")},
            slide={"fosm": .86}, conferido={"fosm": .864, "form": .898}),
    Exemplo("cap5_3_exponencial", "5.3 Função exponencial", "curso, seção 5.3", "Função muito curva: o método de primeira ordem pela média (FOSM) erra por completo e o ponto de projeto exige várias iterações.",
            "exp(x1 + 6) - x2", {"x1": ("normal", 1, 2), "x2": ("normal", 2, 2)}, correlacao={("x1", "x2"): -.5}, slide={"form": 2.69}, conferido={"form": 2.691},
            nota="O enunciado diz correlação de 0,5, mas a matriz usada no slide é -0,5. Com 0,5, β = 3,641."),
    Exemplo("cap5_4_sapata", "5.4 Sapata com lognormais", "curso, seção 5.4", "Coesão, ângulo de atrito e tensão aplicada lognormais.", HANSEN + "qu - q",
            {"c": ("lognormal", 15, 3), "phi": ("lognormal", 20, 2), "q": ("lognormal", 120, 24)}, {"B": 1.5, "Df": 0.0, "gama": 17.0}, {},
            {"c": _C, "phi": _PHI, **_GEO}, slide={"form": 2.8287}, conferido={"form": 2.672},
            nota="O Solver do slide parou antes do mínimo, e o parâmetro λ da planilha não é ln μ - ζ²/2."),
    Exemplo("cap5_4_estaca", "5.4 Estaca com lognormais", "curso, seção 5.4", "Resistências de ponta e lateral contra cargas permanente e variável, todas lognormais.", "RS + RT - QL - QD",
            {"RS": ("lognormal", 600, 180), "RT": ("lognormal", 200, 60), "QL": ("lognormal", 100, 20), "QD": ("lognormal", 300, 30)}, rotulos=_EST,
            slide={"form": 2.858}, conferido={"form": 2.714}, nota="A planilha do slide usa λ = ln μ, sem o termo -ζ²/2. Com esse erro, sai exatamente 2,858."),
    Exemplo("prova_p1", "Prova, problema 1: momento resistente", "prova do curso, problema 1", "Momento resistente Y Z contra o momento aplicado M.", "Y * Z - M",
            {"Y": ("normal", 40, 5), "Z": ("normal", 50, 2.5), "M": ("normal", 1600, 200)},
            rotulos={"Y": ("Tensão de escoamento", ""), "Z": ("Módulo resistente", ""), "M": ("Momento aplicado", "")}, slide={"fosm": 1.193}, conferido={"fosm": 1.193, "form": 1.204}),
    Exemplo("cap9_fatores", "9 Fatores parciais de uma estaca", "curso, capítulo 9", "Ponto de projeto convertido em fatores parciais de resistência e de carga, com β de 3,0.", "RS + RT - QL - QD",
            {"RS": ("lognormal", 600, 120), "RT": ("lognormal", 200, 60), "QL": ("lognormal", 75.96, 22.028), "QD": ("lognormal", 379.8, 26.586)}, rotulos=_EST,
            nominais={"RS": 600, "RT": 200, "QL": 66.052, "QD": 351.67}, slide={"form": 3.0}, conferido={"form": 3.0}),
)}
