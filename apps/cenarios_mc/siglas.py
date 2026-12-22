"""Siglas e símbolos do app e do relatório, sempre com a explicação do que são."""

SIGLAS = [
    ("ABNT", "Associação Brasileira de Normas Técnicas", "entidade que publica as normas técnicas brasileiras (NBR)"),
    ("CSV", "valores separados por delimitador (Comma-Separated Values)", "tabela em texto que o Excel abre"),
    ("CV", "coeficiente de variação", "desvio padrão dividido pela média; mede o quanto os valores se espalham. CV de 0,20 significa desvio padrão igual a 20% da média"),
    ("FORM", "método de confiabilidade de primeira ordem (First-Order Reliability Method)", "procura a combinação mais provável de valores que leva à falha, o ponto de projeto"),
    ("FS", "fator de segurança", "resistência dividida pela solicitação. FS de 2,0 significa resistência igual ao dobro da solicitação"),
    ("JSON", "formato de texto para dados (JavaScript Object Notation)", "guarda a configuração da análise para repeti-la"),
    ("NBR", "Norma Brasileira", "norma técnica publicada pela ABNT"),
    ("pf", "probabilidade de falha", "chance de o fator de segurança (FS) ficar abaixo de 1. pf de 0,1% equivale a uma falha em cada 1.000 casos"),
    ("SPT", "sondagem à percussão (Standard Penetration Test)", "ensaio de campo que crava um amostrador no solo com golpes de um martelo padronizado"),
]
SIMBOLOS = [
    ("β", "índice de confiabilidade", "distância entre o projeto e a falha, em desvios padrão. Quanto maior, menor a pf"),
    ("FSmín", "fator de segurança mínimo", "valor exigido pela norma ou pelo projetista"),
    ("N", "número de simulações", "quantas combinações de valores foram sorteadas; nos modelos com sondagem, N com índice é o número de golpes do SPT"),
    ("N_SPT", "índice de resistência à penetração", "número de golpes para cravar os 30 cm finais do amostrador na sondagem à percussão (SPT)"),
    ("Φ", "função de distribuição acumulada da normal padrão", "converte β em probabilidade de falha (pf)"),
    ("q5% e q95%", "quantis de 5% e de 95%", "valores que deixam 5% e 95% das simulações abaixo deles"),
    ("ρ", "coeficiente de correlação", "de -1 a 1; mede o quanto duas variáveis variam juntas. Negativo indica que, quando uma sobe, a outra tende a cair"),
    ("ρs", "correlação de postos de Spearman", "correlação entre as posições dos valores ordenados. Perto de 1 ou de -1, a entrada comanda o FS"),
    ("z", "normal padrão", "número sorteado com média 0 e desvio padrão 1, convertido depois no valor de cada variável"),
    ("μ e σ", "média e desvio padrão", "valor central e dispersão de uma grandeza"),
    ("λ e ζ", "parâmetros da lognormal", "média e desvio padrão do logaritmo natural da variável"),
]
