"""Siglas e símbolos do app e do relatório, sempre com a explicação do que são."""

SIGLAS = [
    ("ABNT", "Associação Brasileira de Normas Técnicas", "entidade que publica as normas técnicas brasileiras (NBR)"),
    ("CV", "coeficiente de variação", "desvio padrão dividido pela média; mede o quanto os valores se espalham. CV de 0,20 significa desvio padrão igual a 20% da média"),
    ("FORM", "método de confiabilidade de primeira ordem (First-Order Reliability Method)", "procura a combinação mais provável de resistência baixa e carga alta que leva à falha; a distância até ela é o índice de confiabilidade (β)"),
    ("FS", "fator de segurança", "resistência dividida pela solicitação. FS de 2,0 significa resistência igual ao dobro da carga"),
    ("NBR", "Norma Brasileira", "norma técnica publicada pela ABNT"),
    ("pf", "probabilidade de falha", "chance de a solicitação superar a resistência. pf de 0,1% equivale a uma falha em cada 1.000 estacas"),
    ("SPT", "sondagem à percussão (Standard Penetration Test)", "ensaio de campo que crava um amostrador no solo com golpes de um martelo padronizado"),
]
SIMBOLOS = [
    ("β", "índice de confiabilidade", "distância entre o projeto e a falha, medida em desvios padrão da margem de segurança. Quanto maior, menor a pf"),
    ("Φ", "função de distribuição acumulada da normal padrão", "converte β em probabilidade de falha (pf)"),
    ("G e Q", "carga permanente e carga variável por estaca", "em kN"),
    ("M", "viés do método", "resistência medida em prova de carga dividida pela prevista; corrige o erro da fórmula semiempírica"),
    ("N_SPT", "índice de resistência à penetração", "número de golpes para cravar os 30 cm finais do amostrador na sondagem à percussão (SPT)"),
    ("R", "resistência da estaca", "carga que rompe o solo em volta da estaca, em kN"),
    ("RP e RL", "resistência de ponta e resistência lateral", "parcelas de R, em kN"),
    ("Rk e Sk", "resistência e solicitação características", "valores conservadores de R e S"),
    ("S", "solicitação", "carga que chega a uma estaca, em kN"),
    ("v com índice", "coeficiente de variação (CV) da grandeza indicada", "por exemplo, o da resistência ou o da solicitação"),
    ("μ e σ", "média e desvio padrão", "valor central e dispersão de uma grandeza"),
    ("ξ1 e ξ2", "fatores de minoração da NBR 6122", "reduzem a resistência média e a mínima conforme o número de sondagens"),
    ("γ", "fatores de segurança parciais", "γS e γR cobrem a dispersão dos dados; γf majora as ações e γm minora a resistência"),
]


def markdown() -> str:
    """Tabela para a tela."""
    linhas = ["| Sigla ou símbolo | Nome | O que é |", "| --- | --- | --- |"]
    linhas += [f"| **{a.replace('_', chr(92) + '_')}** | {b} | {c} |" for a, b, c in SIGLAS + SIMBOLOS]
    return "\n".join(linhas)
