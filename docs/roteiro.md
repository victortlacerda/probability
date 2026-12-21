# Roadmap de apps de confiabilidade em geotecnia e fundações

Dec 12, 2026 · @Victor

## Visão geral

O plano transforma o curso Probability Analysis in Civil Engineering (Tongji, icourse163) em 11 aplicações de engenharia geotécnica e de fundações, desenvolvidas em 11 fases (0 a 10). Tudo nasce de uma biblioteca central em Python; cada app novo só acrescenta a física do problema (estaca, sapata, muro, talude) por cima dela.

Princípios que valem para todas as fases:

- **Uma biblioteca, vários apps.** Distribuições, Monte Carlo, índice de confiabilidade e probabilidade de falha são escritos uma vez e reaproveitados. Nenhum app reimplementa estatística.
- **Do mais útil para o mais avançado.** Primeiro vêm as ferramentas que você usa já em projeto (fator de segurança probabilístico de Aoki e Monte Carlo de cenários). Depois, os métodos que exigem banco de dados (calibração de fatores de resistência e atualização bayesiana).
- **Validar antes de publicar.** Cada fase termina comparando os resultados com um exemplo resolvido do curso ou da literatura.
- **Sempre o nome completo antes da sigla.** Nas telas, relatórios e documentação dos apps, o termo aparece por extenso e a sigla vem entre parênteses, por exemplo: fator de segurança (FS), probabilidade de falha (pf), índice de confiabilidade (β).
- **Integração com o que já existe.** Os módulos novos entram no GeoPerfil, no app de cortina e muro, nos apps de sapatas, tubulão e blocos de coroamento e no projeto de artigos de equilíbrio limite × elementos finitos.

Ordem resumida: preparação → biblioteca central → estatística por camada → fator de segurança de Aoki → Monte Carlo de cenários → comparador de métodos → recalque e contenções → projeto inverso e sistemas → calibração de fatores de resistência → atualização bayesiana → superfície de resposta para taludes.

## Resumo das fases

Cada fase depende só das anteriores marcadas na coluna "Depende de". As fases 3 e 4 são as duas que você pediu primeiro e ficam prontas logo após a base.

| Fase | Entrega | Capítulos do curso | Depende de | Onde entra |
| --- | --- | --- | --- | --- |
| 0 | Material do curso organizado e repositório criado | Todos | — | GitHub |
| 1 | Biblioteca central de confiabilidade | 1 a 5 e 7 | 0 | Todos os apps |
| 2 | Estatística geotécnica por camada | 2 e 3 | 1 | GeoPerfil |
| 3 | Fator de segurança probabilístico de Aoki | 2 a 4 e 8 | 1 e 2 | App novo de estacas |
| 4 | Monte Carlo de cenários do fator de segurança | 7 | 1 | App novo, motor genérico |
| 5 | Comparador de métodos de confiabilidade | 4, 5 e 7 | 1 e 4 | Ferramenta didática e de verificação |
| 6 | Recalque probabilístico e contenções probabilísticas | 7 | 2 e 4 | Apps de sapatas e de cortina e muro |
| 7 | Projeto inverso, custo × risco e bloco como sistema | 1, 5 e 9 | 3 e 5 | Apps de tubulão e de blocos de coroamento |
| 8 | Calibração de fatores de resistência | 8 e 9 | 3 | App novo e artigo |
| 9 | Atualização bayesiana com provas de carga | 10 a 12 | 3 e 8 | App de estacas |
| 10 | Superfície de resposta para taludes | 6 | 4 e 5 | Projeto de artigos de equilíbrio limite × elementos finitos |

## Fase 0 — Preparação

Objetivo: ter as equações, os exemplos resolvidos e a estrutura do código prontos antes de escrever qualquer app.

1. **Extrair o conteúdo do curso.** Passar os slides e vídeos dos capítulos 1 a 12 pelo agente-videoaula. Prioridade para os capítulos 4 (método de confiabilidade de primeira ordem pela média e método das estimativas pontuais), 5 (método avançado de confiabilidade de primeira ordem), 7 (simulação de Monte Carlo) e 8 (projeto por fatores de carga e resistência).
2. **Montar o caderno de equações.** Uma página por método, com a equação, as hipóteses e o exemplo numérico do curso. Esses exemplos viram os testes automáticos da Fase 1.
3. **Separar os exemplos de fundações.** O exemplo 8.4 do curso (revisão do código de estacas de Xangai, com fator de resistência γR = 1,6 calibrado com dados locais) é o modelo das Fases 3 e 8.
4. **Reunir a bibliografia brasileira.** Livro de Cintra e Aoki sobre fundações por estacas (capítulo de segurança e confiabilidade), NBR 6122 e artigos sobre o fator de segurança probabilístico de Aoki, entre eles Barros et al. (2010) e Rubatino et al. (2020), já analisados na Fase 3.
5. **Criar o repositório.** Um repositório `geo-confiabilidade` no GitHub com a estrutura abaixo.

```
geo-confiabilidade/
  nucleo/        distribuicoes, monte_carlo, fosm, pem, form, sistemas, bayes
  geotecnia/     capacidade_estacas, sapatas, recalque, muros, taludes
  apps/          aoki_probabilistico, cenarios_mc, comparador, ...
  dados/         sondagens, provas_de_carga
  testes/        exemplos do curso com resultado esperado
  docs/
```

Entregável: caderno de equações, lista de exemplos de validação e repositório criado.

Stack sugerida: Python, NumPy, SciPy, pandas e Matplotlib/Plotly no núcleo; página HTML com servidor Python local para as interfaces, no padrão dos apps de contenção. Use a cor de destaque azul rgb(21, 102, 209) nos apps.

## Fase 1 — Biblioteca central de confiabilidade

Objetivo: um pacote Python que recebe uma função de desempenho e variáveis aleatórias e devolve a probabilidade de falha (pf) e o índice de confiabilidade (β) por vários métodos. Todos os apps seguintes usam esse pacote.

O conceito central é a função de desempenho g, também chamada de margem de segurança: g = resistência − solicitação. A falha ocorre quando g < 0. Com resistência e solicitação normais e independentes:

```latex
\beta = \frac{\mu_R - \mu_S}{\sqrt{\sigma_R^2 + \sigma_S^2}} \qquad p_f = \Phi(-\beta)
```

### Passo a passo

1. **Módulo de distribuições (capítulos 2 e 3).** Normal, lognormal, uniforme, triangular, gama, Weibull, Gumbel e beta. Cada uma é criada a partir da média e do coeficiente de variação (CV), que é como o engenheiro pensa, e não a partir dos parâmetros internos da distribuição.
2. **Ajuste de distribuições aos dados.** Estimativa por máxima verossimilhança e testes de aderência de Kolmogorov-Smirnov (KS) e Anderson-Darling (AD). Será usado na Fase 2.
3. **Geração de amostras (capítulos 7.1 e 7.2).** Transformada inversa para variáveis isoladas. Para variáveis correlacionadas, como coesão efetiva (c') e ângulo de atrito efetivo (φ'), usar decomposição de Cholesky da matriz de correlação e a transformação de Nataf para distribuições não normais.
4. **Simulação de Monte Carlo (capítulos 7.3 e 7.4).** pf = número de falhas / número de simulações. Calcular também o coeficiente de variação (CV) da própria estimativa da pf e o gráfico de convergência, para saber se o número de simulações bastou.
5. **Amostragem por importância (capítulo 7.5).** Para pf pequenas (10⁻⁴ ou menos), concentra as amostras perto do ponto de projeto e reduz o número de simulações em ordens de grandeza.
6. **Método de confiabilidade de primeira ordem pela média (FOSM, capítulo 4).** Expansão de Taylor de primeira ordem em torno da média; derivadas calculadas numericamente.
7. **Método das estimativas pontuais de Rosenblueth (PEM, capítulo 4).** Avalia a função em 2ⁿ combinações de média ± desvio padrão. Bom para quando cada avaliação é cara (Plaxis, Slide).
8. **Método avançado de confiabilidade de primeira ordem (AFORM ou FORM, capítulo 5).** Algoritmo de Hasofer-Lind-Rackwitz-Fiessler (HL-RF): encontra o ponto de projeto no espaço normal padrão, o índice de confiabilidade (β) e os fatores de sensibilidade (α) de cada variável.
9. **Sistemas (capítulo 1).** Probabilidade de falha de sistemas em série (qualquer modo derruba a estrutura) e em paralelo (todos precisam falhar), com os limites inferior e superior.
10. **Testes automáticos.** Cada método deve reproduzir os exemplos resolvidos do curso com erro menor que 1% (Monte Carlo: dentro do intervalo de confiança). Incluir os casos de Barros et al. (2010) e Rubatino et al. (2020) e um teste que compare normal e lognormal com a mesma média e o mesmo desvio padrão.

### Interface do pacote

```python
from nucleo import Variavel, analisar

R = Variavel('lognormal', media=1200, cv=0.30)   # resistência da estaca, kN
S = Variavel('normal', media=600, cv=0.10)       # carga no topo, kN
res = analisar(lambda R, S: R - S, {'R': R, 'S': S},
               metodos=['fosm', 'pem', 'form', 'monte_carlo'])
print(res.tabela())  # β, pf e tempo de cada método
```

Entregável: pacote instalável com `pip install -e .`, testes passando e documentação de cada função.

## Fase 2 — Estatística geotécnica por camada (módulo do GeoPerfil)

Objetivo: transformar as sondagens de um terreno em variáveis aleatórias por camada, com média, coeficiente de variação (CV), distribuição ajustada e valor característico. Essa é a entrada de dados de todos os apps seguintes, por isso vem antes deles.

### Passo a passo

1. **Importar as sondagens.** Ler o índice de resistência à penetração da sondagem à percussão (N\_SPT) de cada furo no formato que o GeoPerfil já usa, com profundidade, camada e nível d'água.
2. **Definir as unidades geotécnicas.** Agrupar os trechos de mesma camada de todos os furos. O usuário confirma ou ajusta o agrupamento no perfil.
3. **Separar tendência e variabilidade.** Ajustar uma reta N\_SPT × profundidade por camada. A tendência é a parte previsível; o resíduo em torno dela é a parte aleatória. Sem essa separação, o CV sai inflado em camadas que crescem com a profundidade.
4. **Ajustar a distribuição aos resíduos (capítulos 2 e 3).** Testar normal, lognormal e Weibull com os testes de Kolmogorov-Smirnov (KS) e Anderson-Darling (AD). Mostrar o histograma com as curvas sobrepostas e o gráfico de probabilidade.
5. **Calcular o valor característico.** Pela média com 95% de confiança, como no Eurocódigo 7 (EC7), e pelo quantil de 5%. Mostrar os dois, porque a escolha depende de o mecanismo de ruptura mobilizar a média de um volume grande ou um ponto fraco.
6. **Estimar a escala de flutuação.** Calcular a autocorrelação dos resíduos com a profundidade. Ela indica até que distância os valores "se parecem". Com ela se aplica a redução de variância: a resistência média ao longo de um fuste de estaca de 15 m varia menos que o N\_SPT de um ponto isolado.
7. **Converter para parâmetros de projeto.** Aplicar as correlações usuais do N\_SPT para ângulo de atrito efetivo (φ'), módulo de elasticidade (E) e resistência não drenada (su), somando a incerteza da própria correlação (erro do modelo de transformação).
8. **Exportar.** Um arquivo JSON por terreno com as variáveis aleatórias de cada camada, lido diretamente pela biblioteca da Fase 1.

Entregável: aba "Estatística" no GeoPerfil, com tabela por camada (média, desvio padrão, CV, distribuição, valor característico) e exportação para os outros apps.

Validação: comparar os CVs obtidos com as faixas publicadas na literatura para o N\_SPT e para os parâmetros derivados.

## Fase 3 — App do fator de segurança probabilístico de Aoki

Objetivo: mostrar, para um estaqueamento real, que o mesmo fator de segurança global (FS) pode esconder probabilidades de falha (pf) muito diferentes, e calcular o índice de confiabilidade (β) do projeto. A ideia de Aoki é tratar a resistência das estacas e as cargas do estaqueamento como duas populações estatísticas. A segurança depende da distância entre as médias e também da dispersão de cada uma.

Com resistência (R) e solicitação (S) lognormais, o índice de confiabilidade fica em função do fator de segurança médio e dos coeficientes de variação (vR e vS):

```latex
\beta = \frac{\ln\left(FS_{med}\sqrt{\dfrac{1+v_S^2}{1+v_R^2}}\right)}{\sqrt{\ln\left[(1+v_R^2)(1+v_S^2)\right]}} \qquad FS_{med} = \frac{\mu_R}{\mu_S}
```

### Passo a passo

1. **Entrada de dados.** Sondagens e estatística por camada (Fase 2), locação das estacas, tipo e diâmetro da estaca e planilha de cargas por pilar, com carga permanente e carga variável separadas.
2. **Capacidade de carga por furo.** Para cada sondagem e cada comprimento candidato, calcular a resistência da estaca pelos métodos semiempíricos de Aoki-Velloso, Décourt-Quaresma e Teixeira. Cada furo gera um valor de resistência; o conjunto forma a amostra de R.
3. **Associar estacas a sondagens.** Cada estaca recebe o furo mais próximo (polígonos de Voronoi na planta). Isso permite mapear onde estão as estacas menos seguras.
4. **Estatística da resistência e da solicitação.** Calcular média, desvio padrão e coeficiente de variação de R e de S. Ajustar a distribuição com o módulo da Fase 1.
5. **Incluir a incerteza do método.** Multiplicar R por um fator de viés do método semiempírico (razão entre resistência medida e prevista), com média e coeficiente de variação. Começar com valores da literatura; a Fase 8 vai substituí-los por valores calibrados com dados próprios.
6. **Calcular os indicadores.** Fator de segurança médio, fator de segurança característico (resistência característica / solicitação característica), índice de confiabilidade (β) pelas fórmulas normal e lognormal e probabilidade de falha (pf). Conferir com Monte Carlo da Fase 1.
7. **Gráficos.** Curvas de pf em função do FS para vários coeficientes de variação da resistência (0,10 a 0,50), com o ponto do projeto marcado. Mapa da planta com as estacas coloridas pela pf. Gráfico de pf em função do comprimento da estaca.
8. **Verificação normativa.** Mostrar lado a lado o atendimento à NBR 6122 (fator de segurança global ou fatores parciais) e a pf obtida, comparada com uma pf alvo escolhida pelo usuário.
9. **Relatório.** PDF com dados de entrada, tabelas, gráficos e conclusão, no formato dos seus outros apps.

### Por que a resistência é modelada como lognormal

A distribuição lognormal representa melhor a resistência da estaca do que a normal, por quatro motivos. Mas ela não é "mais segura": para a resistência, costuma dar índice de confiabilidade (β) maior que a normal, e a diferença na probabilidade de falha (pf) chega a três ordens de grandeza.

1. **Não admite resistência negativa.** A normal se estende até menos infinito. Com coeficiente de variação (CV) de 40%, uma resistência normal tem 0,6% de chance de ser negativa, o que é fisicamente impossível e ainda entra no cálculo da pf.
2. **Assimetria dos dados reais.** Resistências e razões entre resistência medida e prevista em provas de carga mostram cauda longa à direita: algumas estacas muito mais resistentes que a média e nenhuma abaixo de zero. A lognormal tem exatamente essa forma, e é a distribuição usual nas calibrações de fatores de resistência da literatura internacional.
3. **Origem multiplicativa.** A capacidade de carga é um produto: índice de resistência à penetração (N\_SPT) × coeficientes do solo e da estaca × área, multiplicado ainda pelo erro do método. O logaritmo de um produto é uma soma, e uma soma de muitos efeitos tende à normal (teorema central do limite). Logo, o produto tende à lognormal.
4. **Coerência com o fator de segurança.** O fator de segurança (FS) é uma razão, e ln(R/S) = ln R − ln S. Com resistência (R) e solicitação (S) lognormais, a margem em logaritmo é exatamente normal, e o índice de confiabilidade tem a fórmula fechada mostrada acima, sem aproximação.

O efeito nos casos publicados (valores recalculados com os dados dos artigos de referência):

| Caso | FS médio | CV da resistência | CV da solicitação | β e pf com normal | β e pf com lognormal |
| --- | --- | --- | --- | --- | --- |
| Barros et al. (2010), solução 1 | 2,08 | 11,7% | 8,1% | 4,22 · 1 em 81 mil | 5,15 · 1 em 7,7 milhões |
| Barros et al. (2010), solução 2 | 2,00 | 19,7% | 8,1% | 2,48 · 1 em 152 | 3,20 · 1 em 1.400 |
| Rubatino et al. (2020) | 3,37 | 21,5% | 11,7% | 3,24 · 1 em 1.650 | 4,96 · 1 em 2,8 milhões |

Como ler: a cauda inferior da lognormal é mais curta que a da normal com a mesma média e desvio padrão, então a normal é conservadora para a resistência. Para a solicitação acontece o contrário: a cauda superior da lognormal é mais longa, e ela é a escolha conservadora. A escolha da distribuição pesa tanto quanto o coeficiente de variação.

O que o app faz com isso:

- Ajusta normal e lognormal aos dados e mostra os testes de aderência (Fase 2). Com poucas amostras (3 valores por estaca, ou 31 estacas), os dados raramente distinguem as duas caudas, então a escolha é uma decisão de modelagem e precisa ficar visível.
- Mostra β e pf com as duas distribuições lado a lado, sempre.
- Usa lognormal como padrão para a resistência quando os dados não a contradizem, e apresenta a normal como verificação conservadora.

### Contribuições dos artigos de referência

**Relação direta entre fator de segurança e índice de confiabilidade (Barros et al., 2010).** Com resistência e solicitação normais e coeficientes de variação vR e vS:

```latex
\beta = \frac{1 - 1/FS}{\sqrt{v_R^2 + (1/FS)^2\, v_S^2}} \qquad FS = \frac{1 + \beta\sqrt{v_S^2 + v_R^2 - \beta^2 v_S^2 v_R^2}}{1 - \beta^2 v_R^2}
```

**Decomposição do fator de segurança em fatores parciais (Barros et al., 2010).** O fator de segurança global se divide em uma parte que vem da dispersão dos dados, com fator parcial da solicitação (γS) e fator parcial da resistência (γR), e outra fixada em norma, com fator de majoração das ações (γf) e fator de minoração das resistências (γm). Os valores característicos usam o quantil de 5%:

```latex
FS = (\gamma_S\,\gamma_R)(\gamma_f\,\gamma_m) = \frac{R_m}{S_m} \qquad S_k = S_m + 1{,}645\,\sigma_S \qquad R_k = R_m - 1{,}645\,\sigma_R
```

O app mostra essa decomposição e diz se a NBR 6122 é atendida com e sem prova de carga.

**Amostra de resistência a partir da sondagem à percussão (SPT) (Barros et al., 2010).** Para cada estaca, calcular a resistência com o índice de resistência à penetração (N\_SPT) da cota de apoio, de 1 m acima e de 1 m abaixo: três valores por estaca. Cada furo de sondagem define o estaqueamento dos pilares da sua área de influência, o que corresponde ao passo 3 acima.

**Comparação de soluções de estaqueamento (Barros et al., 2010).** Duas soluções com fator de segurança próximo de 2,0 deram índices de confiabilidade de 4,22 e 2,48. Ignorar a variabilidade do solo levou a 4,41, valor otimista. O app terá uma tela para comparar soluções e um alerta quando o coeficiente de variação da resistência parecer baixo demais para o terreno.

**Resistência pelo controle de cravação (Rubatino et al., 2020).** Em estacas cravadas, a carga de ruptura de cada estaca pode ser estimada pela nega, com as fórmulas dinâmicas de Brix e dos Holandeses. O app aceita o diário de cravação como fonte de resistência, o que permite calcular a confiabilidade da obra executada e não só a do projeto.

**Menu de índice de confiabilidade alvo (Rubatino et al., 2020).** O app oferece as referências abaixo e informa o período de referência de cada uma, porque uma probabilidade anual não é comparável com uma de 50 anos.

| Referência | Situação | Período | β alvo |
| --- | --- | --- | --- |
| Ábaco de Whitman (1984) | Fundações, pf de 1% a 0,1% | Anual | 2,33 a 3,09 |
| Eurocódigo EN 1990, classe de confiabilidade RC1 | Consequência baixa | 1 ano / 50 anos | 4,2 / 3,3 |
| Eurocódigo EN 1990, classe de confiabilidade RC2 | Consequência média | 1 ano / 50 anos | 4,7 / 3,8 |
| Eurocódigo EN 1990, classe de confiabilidade RC3 | Consequência alta | 1 ano / 50 anos | 5,2 / 4,3 |

**Limitações dos dois artigos que o app supera.** Os dois supõem resistência e solicitação normais, tratam as estacas de um mesmo bloco como independentes (ver Fase 7C) e tomam o resultado do método semiempírico como verdadeiro, sem o viés do método (passo 5 acima e Fase 8). No artigo de Rubatino et al., o Monte Carlo concorda com a fórmula fechada porque sorteia das mesmas normais, então não é uma verificação independente.

Entregável: app em página HTML e memória de cálculo passo a passo em PDF, Word e HTML, no padrão da ABNT.

Validação: reproduzir os dois casos publicados, com distribuição normal. Barros et al. (2010): fator de segurança de 2,08 e índice de confiabilidade de 4,22 na solução 1; 2,00 e 2,48 na solução 2. Rubatino et al. (2020): índice de confiabilidade de 3,24 e probabilidade de ruína de 0,060% para 31 estacas. Reproduzir também os exemplos do capítulo 8 do curso (8.1 análise de incerteza do fator de segurança e 8.2 avaliação da confiabilidade do fator de segurança de projeto).

## Fase 4 — Simulação de Monte Carlo de cenários do fator de segurança

Objetivo: um motor genérico que roda milhares de combinações dos parâmetros do solo e das cargas, gera a distribuição do fator de segurança (FS) e compara cenários de projeto. Serve para qualquer problema que tenha uma fórmula de FS.

### Passo a passo

1. **Biblioteca de modelos de FS.** Cada modelo é uma função com entradas nomeadas: capacidade de carga de sapata (Terzaghi, Meyerhof, Vesić), capacidade de estaca (métodos da Fase 3), tubulão, muro de arrimo (tombamento, deslizamento, capacidade da base) e talude infinito. O usuário também pode escrever a própria fórmula.
2. **Definição das variáveis aleatórias.** Para cada entrada, escolher entre valor fixo e variável aleatória (distribuição, média, coeficiente de variação). Os valores podem vir da Fase 2 com um clique. Faixas típicas de coeficiente de variação da literatura aparecem como sugestão.
3. **Correlação entre variáveis (capítulo 7.2).** Matriz de correlação editável, por exemplo correlação negativa entre coesão efetiva (c') e ângulo de atrito efetivo (φ'). Gerar as amostras correlacionadas com a biblioteca da Fase 1.
4. **Cenários.** Cada cenário altera médias ou fixa valores: nível d'água alto e baixo, carga máxima, solo pessimista, escavação ao lado. O app roda todos com as mesmas sementes aleatórias, para que a diferença entre cenários seja só do cenário.
5. **Execução e convergência.** Começar com 10 mil simulações e aumentar até que o coeficiente de variação da estimativa da probabilidade de falha (pf) fique abaixo de 10%. Se a pf for muito baixa, trocar automaticamente para amostragem por importância (capítulo 7.5).
6. **Resultados por cenário.** Histograma e curva acumulada do FS, média, desvio padrão, quantis de 5% e 95%, probabilidade de FS < 1 (pf) e probabilidade de FS menor que o FS mínimo da norma.
7. **Análise de sensibilidade.** Gráfico de tornado (variação do FS quando cada variável vai do quantil de 10% ao de 90%) e correlação de postos entre cada entrada e o FS. Mostra qual parâmetro merece mais investigação de campo.
8. **Comparação de cenários.** Curvas acumuladas sobrepostas e tabela com FS médio, pf e índice de confiabilidade (β) de cada cenário.
9. **Exportação.** Amostras em CSV, relatório em PDF e a configuração em JSON para repetir a análise.

Entregável: app em página HTML com o motor genérico e os modelos de sapata, estaca, tubulão, muro e talude infinito.

Validação: com variáveis normais e fórmula linear, o resultado precisa bater com a solução analítica. Comparar também com os exemplos de estimativa de probabilidade de falha do capítulo 7.4.

## Fase 5 — Comparador de métodos de confiabilidade

Objetivo: resolver o mesmo problema por quatro métodos lado a lado, mostrando quando cada um é suficiente e quanto custa. É ao mesmo tempo ferramenta de verificação da biblioteca e material didático para aulas e LinkedIn.

### Passo a passo

1. **Escolher o problema.** Qualquer modelo da Fase 4 ou uma função de desempenho escrita pelo usuário.
2. **Rodar os quatro métodos.** Método de confiabilidade de primeira ordem pela média (FOSM), método das estimativas pontuais de Rosenblueth (PEM), método avançado de confiabilidade de primeira ordem (FORM) e simulação de Monte Carlo como referência.
3. **Tabela comparativa.** Índice de confiabilidade (β), probabilidade de falha (pf), número de avaliações da função e erro em relação ao Monte Carlo.
4. **Visualização do método avançado de confiabilidade de primeira ordem (FORM).** Para duas variáveis: o espaço normal padrão, a superfície de falha, o ponto de projeto e a distância β até a origem, com a animação das iterações do algoritmo de Hasofer-Lind-Rackwitz-Fiessler (HL-RF).
5. **Fatores de sensibilidade.** Gráfico dos fatores α² de cada variável (a soma dá 1). Mostra que fração da incerteza vem de cada parâmetro.
6. **Demonstração da falta de invariância do método de primeira ordem pela média (FOSM).** Escrever a mesma função como R − S e como R/S − 1 e mostrar que o método de primeira ordem pela média (FOSM) dá β diferentes, enquanto o método avançado de primeira ordem (FORM) dá o mesmo. É o ponto central do capítulo 5.
7. **Ponto de projeto como fatores parciais.** Converter as coordenadas do ponto de projeto em fatores parciais de resistência e de carga. Essa é a ponte para a calibração da Fase 8.

Entregável: app comparador e um caderno Jupyter com os exemplos dos capítulos 4 e 5.

Validação: os exemplos resolvidos dos capítulos 4 e 5 do curso.

## Fase 6 — Recalque probabilístico e contenções probabilísticas

Objetivo: levar o motor da Fase 4 para dois apps que você já tem, o de sapatas e o de cortina e muro, trocando a verificação determinística por probabilidades de não atender aos limites.

### 6A — Recalque de sapatas e radier

1. **Modelo de recalque.** Método elástico e método de Schmertmann, com módulo de elasticidade (E) por camada vindo das correlações com o N\_SPT da Fase 2.
2. **Variáveis aleatórias.** Módulo de elasticidade, carga de cada pilar e o erro do próprio método de cálculo de recalque.
3. **Correlação entre pilares vizinhos.** O módulo de elasticidade sob dois pilares próximos é parecido; sob pilares distantes, não. Gerar o campo de módulos em planta com a escala de flutuação da Fase 2.
4. **Resultados.** Probabilidade de o recalque de cada sapata passar do admissível e probabilidade de a distorção angular entre pilares vizinhos passar do limite escolhido (por exemplo 1/500). Mapa da planta com essas probabilidades.
5. **Mensagem de projeto.** Mostrar que a distorção angular, e não o recalque absoluto, costuma ser o critério crítico, e que ela só aparece quando o solo varia entre pilares.

### 6B — Muro de arrimo e cortina

1. **Modos de falha do muro.** Tombamento, deslizamento e capacidade de carga da base, cada um com sua função de desempenho e seu fator de segurança (FS).
2. **Variáveis aleatórias.** Ângulo de atrito efetivo (φ') e peso específico do aterro, coesão efetiva (c') e ângulo de atrito efetivo (φ') da fundação, sobrecarga e nível d'água.
3. **Probabilidade de falha por modo.** Monte Carlo e método avançado de confiabilidade de primeira ordem (FORM) para cada modo.
4. **Probabilidade de falha do sistema (capítulo 1).** O muro falha se qualquer modo falhar: sistema em série. Calcular a probabilidade de falha do sistema e os limites inferior e superior. Os modos são correlacionados, porque dependem do mesmo empuxo.
5. **Cortina em balanço.** Probabilidade de a ficha adotada ser insuficiente e distribuição do momento fletor máximo, para dimensionar a armadura com um quantil e não com um valor único.

Entregável: abas "Probabilístico" nos apps de sapatas e de cortina e muro.

Validação: com coeficientes de variação nulos, os resultados têm de coincidir com os cálculos determinísticos atuais dos apps.

## Fase 7 — Projeto inverso, custo × risco e bloco de coroamento como sistema

Objetivo: inverter a pergunta de projeto. Em vez de "qual o fator de segurança (FS) desta estaca?", o app responde "qual comprimento ou diâmetro atinge o índice de confiabilidade (β) alvo?" e "qual solução tem o menor custo total, incluindo o risco?".

### 7A — Projeto inverso por confiabilidade

1. **Definir o alvo.** O usuário escolhe o índice de confiabilidade alvo, ou a probabilidade de falha (pf) alvo.
2. **Varrer a geometria.** Para cada comprimento ou diâmetro candidato, calcular β com o método avançado de confiabilidade de primeira ordem (FORM), que é rápido.
3. **Encontrar a geometria mínima.** Interpolar ou usar busca por bisseção até o menor comprimento que atinge o alvo. Conferir o ponto final com Monte Carlo.
4. **Aplicar a estacas e tubulões.** No tubulão, a variável de projeto é o diâmetro da base e a cota de apoio.
5. **Mostrar o ganho.** Comparar com o comprimento exigido pelo fator de segurança global da norma: em terreno homogêneo, o projeto por confiabilidade pode encurtar a estaca; em terreno variável, pode alongá-la.

### 7B — Otimização custo × risco

1. **Custo inicial.** Custo da estaca por metro, do bloco e da mobilização, informados pelo usuário.
2. **Custo da falha.** Reforço, atraso e dano, também informados pelo usuário.
3. **Custo total esperado.** Custo inicial + probabilidade de falha × custo da falha, calculado para cada geometria.
4. **Gráfico de decisão.** Curva de custo total esperado em função do comprimento, com o mínimo marcado e o comprimento da norma ao lado.

### 7C — Bloco de coroamento como sistema

1. **Modelo do grupo.** Bloco com n estacas e carga do pilar, distribuída pelas estacas (incluindo momentos).
2. **Falha de uma estaca não é falha do bloco.** Quando uma estaca rompe, a carga se redistribui para as outras. O bloco falha quando as restantes não suportam a carga: comportamento de sistema em paralelo (capítulo 1).
3. **Correlação entre estacas do mesmo bloco.** Estacas a 3 diâmetros de distância estão no mesmo solo, então suas resistências são fortemente correlacionadas. Usar a escala de flutuação da Fase 2. Os artigos de Barros et al. (2010) e Rubatino et al. (2020) tratam cada estaca do bloco como amostra independente; mostrar quanto isso muda a probabilidade de falha do bloco.
4. **Resultado.** Probabilidade de falha do bloco para 1, 2, 3, 4 e 6 estacas, mostrando o ganho de redundância e por que blocos de 1 e 2 estacas pedem mais cuidado.

Entregável: abas novas nos apps de tubulão e de blocos de coroamento e uma tela de projeto inverso no app de Aoki.

Validação: para correlação total entre estacas, a probabilidade de falha do bloco deve ser igual à de uma estaca isolada com a carga média; para estacas independentes, deve bater com o cálculo de sistema em paralelo.

## Fase 8 — Calibração de fatores de resistência

Objetivo: repetir, com dados brasileiros, o que o exemplo 8.4 do curso fez em Xangai. A partir de provas de carga, calcular o fator de resistência de cada método semiempírico que atinge o índice de confiabilidade (β) alvo, no formato do projeto por fatores de carga e resistência (LRFD).

A equação de projeto do curso, com resistência nominal (Rn), carga permanente (QD) e carga variável (QL):

```latex
\frac{R_n}{\gamma_R} = \gamma_D Q_{Dn} + \gamma_L Q_{Ln}
```

### Passo a passo

1. **Montar o banco de provas de carga.** Para cada prova de carga estática (PCE): tipo e dimensões da estaca, sondagem mais próxima, curva carga × recalque. Fontes: obras em que você atuou (se puder usar os dados) e bancos publicados em artigos e dissertações brasileiras.
2. **Definir a resistência medida.** Interpretar cada curva por um critério único e documentado: ruptura convencional da NBR 6122, extrapolação de Van der Veen ou critério de Décourt. O critério muda o resultado, por isso fica registrado.
3. **Calcular a resistência prevista.** Rodar Aoki-Velloso, Décourt-Quaresma e Teixeira para cada estaca do banco com o código da Fase 3.
4. **Estatística do viés.** Viés = resistência medida / resistência prevista. Calcular média, coeficiente de variação (CV) e distribuição do viés por método e por tipo de estaca. Verificar valores atípicos e se o viés depende da magnitude da resistência.
5. **Estatística das cargas.** Viés e coeficiente de variação das cargas permanente e variável, tirados da literatura de confiabilidade estrutural.
6. **Escolher o índice de confiabilidade alvo.** Testar uma faixa (por exemplo, β de 2,0 a 3,5) e mostrar a sensibilidade.
7. **Calibrar (capítulos 8.3 e 9).** Primeiro pela fórmula fechada lognormal do método de confiabilidade de primeira ordem pela média (FOSM); depois refinar com o método avançado de confiabilidade de primeira ordem (FORM) ou Monte Carlo, procurando o fator de resistência que dá exatamente o β alvo.
8. **Comparar os métodos.** Um método menos disperso merece fator de resistência menor, mesmo que seja conservador em média. Mostrar a eficiência de cada método (viés médio dividido pelo fator de resistência γR: quanto maior, menos o método desperdiça) e o fator de segurança global (FS) equivalente para comparar com a NBR 6122.
9. **Alimentar a Fase 3.** Os vieses calibrados substituem os valores de literatura no app de Aoki.

Entregável: app de calibração com o banco de dados em planilha e um artigo técnico.

Validação: reproduzir o γR = 1,6 do exemplo de Xangai com os dados do slide 8.4.

Ponto de atenção: esta fase depende de dados. Comece a montar o banco de provas de carga já na Fase 0, em paralelo com o resto.

## Fase 9 — Atualização bayesiana com provas de carga

Objetivo: juntar o que se sabia antes da obra (previsão semiempírica) com o que a obra mostrou (provas de carga e ensaios dinâmicos), obtendo uma resistência atualizada e uma probabilidade de falha (pf) atualizada. Responde a duas perguntas práticas: quanto a segurança melhora com os ensaios e quantos ensaios compensam.

O teorema de Bayes do capítulo 10, com parâmetro θ (por exemplo, o viés do método neste terreno) e dados D:

```latex
f(\theta \mid D) \propto L(D \mid \theta)\, f(\theta)
```

### Passo a passo

1. **Distribuição a priori.** Viés do método semiempírico vindo da calibração da Fase 8 (ou da literatura, se a Fase 8 ainda não tiver dados).
2. **Verossimilhança das provas de carga que romperam.** Cada prova de carga estática (PCE) levada à ruptura fornece um valor medido do viés.
3. **Verossimilhança das provas de carga que não romperam.** A maioria das provas para em duas vezes a carga de trabalho sem romper. Isso não é um valor medido, é a informação "a resistência é maior que X" (dado censurado). Tratar isso corretamente é o diferencial do app, porque é o caso mais comum na prática.
4. **Ensaios de carregamento dinâmico.** Entram com sua própria incerteza (viés e coeficiente de variação do ensaio dinâmico em relação à prova estática), com peso menor que a prova estática. Em estacas cravadas, a nega de cada estaca (fórmulas dinâmicas de Brix e dos Holandeses, como em Rubatino et al., 2020) entra também como dado, com incerteza maior, mas disponível para todas as estacas da obra.
5. **Solução fechada (capítulo 10).** Para priori lognormal e dados lognormais sem censura, usar as fórmulas conjugadas. É instantâneo e serve de verificação.
6. **Solução geral por Monte Carlo via cadeias de Markov (MCMC, capítulos 11 e 12).** Algoritmo de Metropolis-Hastings para os casos com dados censurados ou distribuições não conjugadas. Mostrar o diagnóstico de convergência das cadeias.
7. **Resultados.** Gráfico com a priori, a verossimilhança e a posteriori sobrepostas. Índice de confiabilidade (β) e probabilidade de falha antes e depois dos ensaios, para o estaqueamento da Fase 3.
8. **Quantos ensaios fazer.** Simular 0, 1, 2, 3 e 5 provas de carga e mostrar o ganho de β (ou a redução de comprimento possível com a Fase 7) contra o custo dos ensaios.
9. **Ligação com a norma.** Comparar com a redução do fator de segurança global (FS) que a NBR 6122 admite quando há provas de carga.

Entregável: aba "Atualização com ensaios" no app de Aoki.

Validação: o resultado por cadeias de Markov tem de coincidir com a solução fechada nos casos conjugados; usar também os exemplos dos capítulos 10 a 12.

## Fase 10 — Superfície de resposta para taludes e artigos de equilíbrio limite × elementos finitos

Objetivo: calcular a probabilidade de falha (pf) de taludes com poucas rodadas do Slide e do Plaxis, usando o método da superfície de resposta (RSM, capítulo 6). Cada análise por elementos finitos leva minutos, então rodar Monte Carlo direto com 10 mil análises é inviável. A superfície de resposta substitui o programa por uma fórmula aproximada e barata.

### Passo a passo

1. **Escolher as variáveis.** Coesão efetiva (c'), ângulo de atrito efetivo (φ'), peso específico e nível d'água de cada material, de 3 a 6 variáveis no total.
2. **Planejar os experimentos.** Planejamento composto central (CCD) em torno das médias: para 4 variáveis, 25 análises.
3. **Rodar as análises.** As suas automações de Slide (equilíbrio limite) e Plaxis (elementos finitos, com redução de parâmetros de resistência) leem a tabela de experimentos, rodam cada caso e devolvem o fator de segurança (FS).
4. **Ajustar a superfície.** Polinômio de segundo grau do FS em função das variáveis, por mínimos quadrados. Conferir o coeficiente de determinação e o erro em pontos que não entraram no ajuste.
5. **Refinar perto do ponto de projeto.** Rodar o método avançado de confiabilidade de primeira ordem (FORM) sobre a superfície, encontrar o ponto de projeto, centrar um novo planejamento nele e reajustar. Repetir até o índice de confiabilidade (β) parar de mudar (normalmente 2 a 3 ciclos).
6. **Calcular a probabilidade de falha.** Método avançado de confiabilidade de primeira ordem (FORM) e Monte Carlo sobre a superfície final. Verificar com algumas análises reais próximas do ponto de projeto.
7. **Comparar equilíbrio limite e elementos finitos.** Mesmo talude, mesmas variáveis: o FS médio, o β, a pf e os fatores de sensibilidade (α) de cada método. A pergunta do artigo: a diferença entre os dois métodos importa mais ou menos que a incerteza dos parâmetros?
8. **Gerar o banco sintético.** Repetir para geometrias e materiais variados, alimentando o projeto de artigos e o banco sintético que você já tem.

Entregável: módulo de superfície de resposta ligado às automações de Slide e Plaxis e pelo menos um artigo técnico.

Validação: num talude simples, comparar a pf pela superfície de resposta com Monte Carlo direto sobre o Slide (que é rápido o bastante para alguns milhares de rodadas) e com os exemplos do capítulo 6.

## Validação, publicação e portfólio

Toda fase só é dada como concluída quando passa nos três critérios abaixo.

1. **Testes automáticos.** Cada exemplo resolvido do curso ou da literatura vira um teste com resultado esperado. Os testes rodam a cada alteração no GitHub.
2. **Casos-limite.** Com coeficiente de variação nulo, o app tem de reproduzir o cálculo determinístico. Com função linear e variáveis normais, todos os métodos têm de concordar.
3. **Revisão de engenharia.** Um caso real de obra, anonimizado, rodado do começo ao fim e conferido à mão.

### Publicação

- **GitHub.** Um repositório para a biblioteca e os apps, com README explicando cada app com o termo completo antes da sigla.
- **LinkedIn.** Cada app concluído vira um projeto no perfil, com título, descrição, competências e PDF de apresentação, como você já faz com os outros projetos.
- **Artigos técnicos.** Três candidatos naturais: fator de segurança probabilístico de Aoki aplicado a um estaqueamento real (Fase 3); calibração de fatores de resistência para métodos semiempíricos brasileiros (Fase 8); probabilidade de falha de taludes por equilíbrio limite × elementos finitos (Fase 10).
- **Material de aula.** O comparador da Fase 5 e as animações do método avançado de confiabilidade de primeira ordem (FORM) servem para videoaulas e para o agente-videoaula.

## Glossário de termos e siglas

| Termo | Sigla | O que é |
| --- | --- | --- |
| Fator de segurança | FS | Resistência dividida pela solicitação |
| Probabilidade de falha | pf | Probabilidade de a solicitação superar a resistência |
| Índice de confiabilidade | β | Distância, em desvios padrão, entre a condição média e a falha; pf = Φ(−β) |
| Coeficiente de variação | CV | Desvio padrão dividido pela média |
| Fatores de sensibilidade | α | Peso de cada variável na incerteza total, saída do método avançado de confiabilidade de primeira ordem (FORM) |
| Método de confiabilidade de primeira ordem pela média | FOSM | Expansão de Taylor de primeira ordem em torno das médias |
| Método das estimativas pontuais | PEM | Método de Rosenblueth, com 2ⁿ avaliações da função |
| Método avançado de confiabilidade de primeira ordem | AFORM ou FORM | Busca do ponto de projeto no espaço normal padrão |
| Algoritmo de Hasofer-Lind-Rackwitz-Fiessler | HL-RF | Algoritmo iterativo usado no método avançado de confiabilidade de primeira ordem (FORM) |
| Método da superfície de resposta | RSM | Substituição de um programa caro por um polinômio ajustado |
| Planejamento composto central | CCD | Conjunto de análises usado para ajustar a superfície de resposta |
| Monte Carlo via cadeias de Markov | MCMC | Amostragem da distribuição a posteriori na atualização bayesiana |
| Projeto por fatores de carga e resistência | LRFD | Formato de norma com fatores parciais calibrados por confiabilidade |
| Prova de carga estática | PCE | Ensaio de campo que mede a curva carga × recalque da estaca |
| Prova de carga em placa | PCP | Ensaio de placa para fundações diretas |
| Índice de resistência à penetração do SPT | N\_SPT | Golpes para cravar 30 cm o amostrador do ensaio de sondagem à percussão (SPT) |
| Coesão efetiva | c' | Parâmetro de resistência em tensões efetivas |
| Ângulo de atrito efetivo | φ' | Parâmetro de resistência em tensões efetivas |
| Resistência não drenada | su | Resistência de solos argilosos sem drenagem |
| Módulo de elasticidade | E | Rigidez do solo usada no cálculo de recalque |
| Eurocódigo 7 | EC7 | Norma europeia de projeto geotécnico |
| Testes de Kolmogorov-Smirnov e Anderson-Darling | KS e AD | Testes de aderência de uma distribuição aos dados |

## Referências

- Barros, R.; Stripari Munhoz, F.; Souza, T. J.; Cintra, J. C. A.; Aoki, N. (2010). Determinação do índice de confiabilidade e da probabilidade de ruína de fundações em estacas: estudo de caso. XXXIV Jornadas Sul-Americanas de Engenharia Estrutural, San Juan, Argentina.
- Rubatino, F. S.; Batista, S. H.; Duarte, L. N. (2020). Probabilidade de ruína: aplicação dos métodos de Aoki e Monte Carlo. XX Congresso Brasileiro de Mecânica dos Solos e Engenharia Geotécnica (COBRAMSEG), Campinas. [doi.org/10.4322/cobramseg.2022.0328](https://doi.org/10.4322/cobramseg.2022.0328)
- Curso Probability Analysis in Civil Engineering, Universidade de Tongji, icourse163 (capítulos 1 a 12).
