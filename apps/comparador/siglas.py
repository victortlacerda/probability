"""Siglas e símbolos do app e do relatório, sempre com a explicação do que são."""

SIGLAS = [
    ("ABNT", "Associação Brasileira de Normas Técnicas", "entidade que publica as normas técnicas brasileiras (NBR)"),
    ("CSV", "valores separados por delimitador (Comma-Separated Values)", "tabela em texto que o Excel abre"),
    ("CV", "coeficiente de variação", "desvio padrão dividido pela média; mede o quanto os valores se espalham. CV de 0,20 significa desvio padrão igual a 20% da média"),
    ("FORM", "método avançado de confiabilidade de primeira ordem (First-Order Reliability Method)", "procura o ponto de projeto, a combinação mais provável de valores que leva à falha, e mede a distância até ele"),
    ("FOSM", "método de confiabilidade de primeira ordem pela média (First-Order Second-Moment)", "troca a função por uma reta no ponto das médias; usa só a média e o desvio padrão de cada variável"),
    ("FS", "fator de segurança", "resistência dividida pela solicitação. FS de 2,0 significa resistência igual ao dobro da solicitação"),
    ("GIF", "formato de imagem animada (Graphics Interchange Format)", "guarda a animação das iterações, para slides e redes sociais"),
    ("HL-RF", "algoritmo de Hasofer-Lind-Rackwitz-Fiessler", "sequência de aproximações por reta que leva ao ponto de projeto do FORM"),
    ("iHL-RF", "algoritmo HL-RF melhorado (improved HL-RF)", "o mesmo algoritmo, com passo reduzido quando o passo inteiro piora a solução"),
    ("JSON", "formato de texto para dados (JavaScript Object Notation)", "guarda a configuração da análise para repeti-la"),
    ("PEM", "método das estimativas pontuais de Rosenblueth (Point Estimate Method)", "calcula a função em todas as combinações de média mais e menos um desvio padrão"),
    ("pf", "probabilidade de falha", "chance de a solicitação superar a resistência. pf de 0,1% equivale a uma falha em cada 1.000 casos"),
]
SIMBOLOS = [
    ("α", "fator de sensibilidade", "cosseno da direção do ponto de projeto; α² é a parcela da incerteza de cada variável, e a soma dá 1"),
    ("β", "índice de confiabilidade", "distância entre o projeto e a falha, em desvios padrão. Quanto maior, menor a pf"),
    ("γ", "fator parcial", "valor no ponto de projeto dividido pelo valor nominal"),
    ("γ²", "importância com correlação", "faz o papel de α² quando as variáveis são correlacionadas, porque α passa a depender da ordem delas"),
    ("Φ", "função de distribuição acumulada da normal padrão", "converte β em probabilidade de falha (pf)"),
    ("g", "função de desempenho", "mede a folga até a falha; a falha ocorre quando g é menor que zero"),
    ("n", "número de variáveis aleatórias", "define o custo do FOSM (2n + 1 avaliações) e do PEM (2 elevado a n)"),
    ("N", "número de simulações", "quantas combinações de valores foram sorteadas"),
    ("R e S", "resistência e solicitação", "o que o terreno ou a estrutura suporta e o que é aplicado"),
    ("u", "variável no espaço normal padrão", "a variável física convertida para média 0 e desvio padrão 1, sem correlação com as outras"),
    ("u* e x*", "ponto de projeto", "a combinação mais provável que leva à falha, no espaço normal padrão e em valores físicos"),
    ("ρ", "coeficiente de correlação", "de -1 a 1; mede o quanto duas variáveis variam juntas"),
    ("μ e σ", "média e desvio padrão", "valor central e dispersão de uma grandeza"),
    ("λ e ζ", "parâmetros da lognormal", "média e desvio padrão do logaritmo natural da variável"),
]
