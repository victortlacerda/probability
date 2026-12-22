# Referência da API — nucleo 0.4.0

Gerado automaticamente por `gerar_docs.py` a partir das docstrings.

## `nucleo.distribuicoes`

Distribuições de probabilidade parametrizadas por média e coeficiente de variação (CV).

O engenheiro pensa em "média 1200 kN, CV 30 %", e não em ``s`` e ``scale`` do
SciPy. A classe :class:`Variavel` faz essa conversão para as oito distribuições
do curso (capítulos 2 e 3):

==============  ===========================================================
tipo            parâmetros internos obtidos de (média, desvio padrão)
==============  ===========================================================
``normal``      :math:`\mu, \sigma`
``lognormal``   :math:`\zeta = \sqrt{\ln(1+V^2)}`, :math:`\lambda = \ln\mu - \zeta^2/2`
``uniforme``    :math:`a,b = \mu \mp \sqrt{3}\,\sigma`
``triangular``  simétrica: :math:`a,b = \mu \mp \sqrt{6}\,\sigma`; ou com ``moda``
``gama``        :math:`k = 1/V^2`, :math:`\theta = \mu V^2`
``weibull``     :math:`k` de :math:`V^2 = \Gamma(1+2/k)/\Gamma(1+1/k)^2 - 1`
``gumbel``      :math:`\alpha = \sigma\sqrt{6}/\pi`, :math:`u = \mu - 0{,}5772\,\alpha` (máximos)
``beta``        no intervalo ``[a, b]`` (padrão [0, 1]) pelo método dos momentos
==============  ===========================================================

Referências: Ang, A. H-S.; Tang, W. H. *Probability Concepts in Engineering*,
2ª ed., Wiley, 2007, cap. 3. Baecher, G. B.; Christian, J. T. *Reliability and
Statistics in Geotechnical Engineering*, Wiley, 2003, cap. 3.

### `Variavel(tipo: 'str', media: 'float', cv: 'float | None' = None, *, desvio: 'float | None' = None, moda: 'float | None' = None, minimo: 'float | None' = None, maximo: 'float | None' = None, extremo: 'str' = 'maximos', nome: 'str | None' = None)` (classe)

```text
Variável aleatória criada a partir da média e do coeficiente de variação (CV).

Parâmetros
----------
tipo : str
    Uma de ``normal``, ``lognormal``, ``uniforme``, ``triangular``, ``gama``,
    ``weibull``, ``gumbel`` ou ``beta``.
media : float
    Média :math:`\mu`.
cv : float, opcional
    Coeficiente de variação :math:`V = \sigma/\mu`. Informe ``cv`` ou ``desvio``.
desvio : float, opcional
    Desvio padrão :math:`\sigma` (útil quando a média é zero ou negativa).
moda : float, opcional
    Só para ``triangular``: moda (pico). Sem ela, a triangular é simétrica.
minimo, maximo : float, opcional
    Só para ``beta``: limites do intervalo (padrão 0 e 1).
extremo : {'maximos', 'minimos'}
    Só para ``gumbel``: tipo I de máximos (padrão, ex.: cargas, cheias) ou de mínimos.
nome : str, opcional
    Rótulo usado em tabelas e gráficos.

Exemplos
--------
>>> R = Variavel('lognormal', media=1200, cv=0.30)
>>> round(R.desvio, 1)
360.0
>>> round(float(R.cdf(600)), 4)  # P(R < 600 kN)
0.0134
```

- **`Variavel.amostrar(self, n: 'int', rng=None) -> 'np.ndarray'`** — Gera ``n`` amostras pela transformada inversa: :math:`x = F^{-1}(U)`, :math:`U \sim U(0,1)`.
- **`Variavel.cdf(self, x)`** — Função de distribuição acumulada (CDF): :math:`F(x) = P(X \le x)`.
- **`Variavel.cv`** — Coeficiente de variação :math:`V = \sigma/|\mu|`.
- **`Variavel.de_scipy(tipo: 'str', dist, nome: 'str | None' = None) -> "'Variavel'"`** — Cria uma :class:`Variavel` a partir de uma distribuição congelada do SciPy.
- **`Variavel.desvio`** — Desvio padrão :math:`\sigma`.
- **`Variavel.dist`** — Distribuição congelada do SciPy (``scipy.stats.rv_frozen``).
- **`Variavel.media`** — Média :math:`\mu`.
- **`Variavel.pdf(self, x)`** — Função densidade de probabilidade (PDF) em ``x``.
- **`Variavel.ppf(self, p)`** — Inversa da CDF (quantil): valor ``x`` com :math:`F(x) = p`.
- **`Variavel.quantil(self, p)`** — Sinônimo de :meth:`ppf` (ex.: ``quantil(0.05)`` = valor característico inferior).
- **`Variavel.x_de_z(self, z)`** — Transforma normal padrão ``z`` em ``x``: :math:`x = F^{-1}(\Phi(z))`.
- **`Variavel.z_de_x(self, x)`** — Transforma ``x`` em normal padrão: :math:`z = \Phi^{-1}(F(x))`.

## `nucleo.ajuste`

Ajuste de distribuições a dados de ensaio.

Para cada distribuição candidata, os parâmetros são estimados por máxima
verossimilhança (MLE, *maximum likelihood estimation*) e a aderência é medida por:

* teste de Kolmogorov-Smirnov (KS): :math:`D_n = \max_x |F_n(x) - F(x)|`;
* teste de Anderson-Darling (AD), que dá mais peso às caudas:

.. math::
   A^2 = -n - \frac{1}{n}\sum_{i=1}^{n} (2i-1)\left[\ln F(x_{(i)}) + \ln\left(1 - F(x_{(n+1-i)})\right)\right]

* critério de informação de Akaike (AIC): :math:`AIC = 2k - 2\ln L`.

Atenção: os valores-p "nominais" dos testes supõem parâmetros conhecidos; como
eles foram estimados dos mesmos dados, ficam otimistas. Use ``bootstrap > 0``
para valores-p corrigidos por *bootstrap* paramétrico (procedimento do tipo
Lilliefors).

Referências: Ang & Tang (2007), cap. 7; D'Agostino, R. B.; Stephens, M. A.
*Goodness-of-Fit Techniques*, Marcel Dekker, 1986.

### `ResultadoAjuste(tipo: 'str', variavel: 'Variavel', ks: 'float', ks_p: 'float', ad: 'float', ad_p: 'float | None', aic: 'float', log_verossimilhanca: 'float', n_parametros: 'int', detalhes: 'dict' = <factory>) -> None` (classe)

```text
Resultado do ajuste de uma distribuição.

Atributos
---------
tipo : str
variavel : Variavel
    Variável pronta para usar em :func:`nucleo.analisar`.
ks, ks_p : float
    Estatística e valor-p de Kolmogorov-Smirnov (KS).
ad, ad_p : float
    Estatística :math:`A^2` de Anderson-Darling (AD) e seu valor-p
    (``None`` sem *bootstrap*).
aic : float
    Critério de informação de Akaike (AIC); menor é melhor.
```


### `ajustar(dados, tipos=None, bootstrap: 'int' = 0, semente=None, criterio: 'str' = 'ad') -> 'list[ResultadoAjuste]'` (função)

```text
Ajusta distribuições aos dados e ordena da melhor para a pior.

Parâmetros
----------
dados : array-like
    Amostra (ex.: valores de c' de vários ensaios). Mínimo de 5 valores.
tipos : lista de str, opcional
    Distribuições candidatas. Padrão: todas as oito.
bootstrap : int
    Número de réplicas do *bootstrap* paramétrico para corrigir os
    valores-p de KS e AD. 0 (padrão) não corrige.
semente : int, opcional
    Semente do gerador aleatório do *bootstrap*.
criterio : {'ad', 'ks', 'aic'}
    Critério de ordenação.

Retorna
-------
list[ResultadoAjuste]
    Do melhor para o pior. Distribuições que não puderam ser ajustadas
    (ex.: lognormal com dados negativos) são omitidas.

Exemplos
--------
>>> import numpy as np
>>> x = Variavel('lognormal', media=20, cv=0.3).amostrar(500, rng=1)
>>> ajustar(x, tipos=['normal', 'lognormal'])[0].tipo
'lognormal'
```

### `estatistica_ad(dados, cdf) -> 'float'` (função)

```text
Estatística :math:`A^2` de Anderson-Darling (AD) para a CDF ``cdf``.
```

### `tabela_ajuste(resultados: 'list[ResultadoAjuste]') -> 'str'` (função)

```text
Tabela de texto com média, CV, KS, AD e AIC de cada ajuste.
```

## `nucleo.transformacao`

Transformação de Nataf: espaço físico X ⇄ espaço normal padrão U.

Cada variável é levada a uma normal padrão correlacionada
:math:`z_i = \Phi^{-1}(F_i(x_i))`, e a correlação entre as ``z`` é removida pela
decomposição de Cholesky :math:`\mathbf{R}_0 = \mathbf{L}\mathbf{L}^T`:

.. math::
   \mathbf{u} = \mathbf{L}^{-1}\mathbf{z}, \qquad \mathbf{z} = \mathbf{L}\mathbf{u}

A correlação "fictícia" :math:`\rho_{0,ij}` entre as normais é a que reproduz a
correlação :math:`\rho_{ij}` pedida entre as variáveis físicas:

.. math::
   \rho_{ij} = \iint \frac{x_i - \mu_i}{\sigma_i}\,\frac{x_j - \mu_j}{\sigma_j}\,
   \varphi_2(z_i, z_j; \rho_{0,ij})\, dz_i\, dz_j

resolvida aqui por quadratura de Gauss-Hermite e pelo método de Brent. Para duas
normais :math:`\rho_0 = \rho`; para duas lognormais há solução fechada,
usada nos testes.

Referências: Liu, P.-L.; Der Kiureghian, A. Multivariate distribution models
with prescribed marginals and covariances. *Probabilistic Engineering
Mechanics*, 1(2), 105-112, 1986. Melchers, R. E.; Beck, A. T. *Structural
Reliability Analysis and Prediction*, 3ª ed., Wiley, 2018, cap. 4.

### `Nataf(variaveis: 'list[Variavel]', correlacao=None)` (classe)

```text
Modelo probabilístico conjunto pela transformação de Nataf.

Parâmetros
----------
variaveis : list[Variavel]
    Marginais, na ordem das colunas de ``x``.
correlacao : array (d, d), opcional
    Matriz de correlação de Pearson entre as variáveis **físicas**.
    ``None`` = independentes.

Atributos
---------
R : matriz de correlação física pedida.
R0 : matriz de correlação equivalente entre as normais.
L : fator de Cholesky de ``R0`` (triangular inferior).
```

- **`Nataf.covariancia`** — Matriz de covariância física :math:`\mathbf{C} = \mathbf{D}\mathbf{R}\mathbf{D}`.
- **`Nataf.desvios`** — Vetor de desvios padrão.
- **`Nataf.medias`** — Vetor de médias.
- **`Nataf.u_para_x(self, u) -> 'np.ndarray'`** — Leva pontos ``u`` (n, d) do espaço normal padrão ao espaço físico.
- **`Nataf.x_para_u(self, x) -> 'np.ndarray'`** — Leva pontos ``x`` (n, d) do espaço físico ao espaço normal padrão.

### `correlacao_nataf(vi: 'Variavel', vj: 'Variavel', rho: 'float') -> 'float'` (função)

```text
Correlação equivalente :math:`\rho_0` entre normais padrão para o par (``vi``, ``vj``).

Levanta ``ValueError`` se ``rho`` não for alcançável com essas marginais.
```

## `nucleo.amostragem`

Geração de amostras (capítulos 7.1 e 7.2).

* Variáveis isoladas: transformada inversa, :math:`x = F^{-1}(u)`, :math:`u \sim U(0,1)`.
* Variáveis correlacionadas (ex.: coesão efetiva c' e ângulo de atrito efetivo
  φ'): normais padrão independentes :math:`\mathbf{u}`, correlação por Cholesky
  :math:`\mathbf{z} = \mathbf{L}\mathbf{u}` e marginais pela transformação de
  Nataf :math:`x_i = F_i^{-1}(\Phi(z_i))`.
* Opcional: amostragem por hipercubo latino (LHS, *Latin hypercube sampling*),
  que estratifica cada marginal e reduz a variância das médias estimadas.

Referência: Ang & Tang (2007), cap. 8; McKay, M. D.; Beckman, R. J.;
Conover, W. J. *Technometrics*, 21(2), 239-245, 1979.

### `amostrar(variaveis: 'dict', n: 'int', correlacao=None, rng=None, metodo: 'str' = 'mc') -> 'dict'` (função)

```text
Gera ``n`` amostras conjuntas das variáveis.

Parâmetros
----------
variaveis : dict[str, Variavel]
n : int
correlacao : dict ou array, opcional
    Ex.: ``{('c', 'phi'): -0.5}``.
rng : int ou numpy.random.Generator, opcional
metodo : {'mc', 'lhs'}

Retorna
-------
dict[str, numpy.ndarray]

Exemplos
--------
>>> v = {'c': Variavel('lognormal', 10, 0.4), 'phi': Variavel('normal', 30, 0.1)}
>>> a = amostrar(v, 20000, {('c', 'phi'): -0.5}, rng=0)
>>> round(float(np.corrcoef(a['c'], a['phi'])[0, 1]), 1)
-0.5
```

### `normais_padrao(n: 'int', d: 'int', rng=None, metodo: 'str' = 'mc') -> 'np.ndarray'` (função)

```text
Matriz (n, d) de normais padrão independentes.

``metodo='mc'`` = amostragem aleatória simples; ``'lhs'`` = hipercubo latino.
```

### `transformada_inversa(variavel: 'Variavel', n: 'int', rng=None) -> 'np.ndarray'` (função)

```text
Amostra uma variável isolada pela transformada inversa :math:`x = F^{-1}(U)`.
```

## `nucleo.problema`

Definição do problema de confiabilidade e do formato dos resultados.

A função de desempenho (ou margem de segurança) é :math:`g(\mathbf{X})`; a
falha ocorre quando :math:`g(\mathbf{X}) < \text{limite}` (padrão 0). Com
``limite=1`` a mesma função pode devolver um fator de segurança (FS), como o
do Slide ou do Plaxis.

### `FuncaoDesempenho(g, nomes, limite: 'float' = 0.0, vetorizada: 'bool | None' = None)` (classe)

```text
Embrulha a função do usuário para avaliar muitos pontos de uma vez.

A função recebe as variáveis por nome, ex. ``lambda R, S: R - S``. Se ela
aceitar vetores NumPy, é chamada uma vez por lote (rápido); senão é chamada
ponto a ponto (útil quando cada avaliação roda Slide ou Plaxis). O número
total de avaliações fica em :attr:`n_avaliacoes`.
```


### `Problema(g, variaveis: 'dict', correlacao=None, limite: 'float' = 0.0, vetorizada: 'bool | None' = None)` (classe)

```text
Problema de confiabilidade: função de desempenho + variáveis aleatórias.

Parâmetros
----------
g : callable
    Função de desempenho com argumentos nomeados iguais às chaves de ``variaveis``.
variaveis : dict[str, Variavel]
correlacao : dict ou array, opcional
    Correlações entre variáveis físicas (ver :func:`matriz_correlacao`).
limite : float
    Falha quando ``g < limite``. Use 1 se ``g`` devolver um fator de segurança (FS).
vetorizada : bool, opcional
    Força (``True``) ou impede (``False``) chamadas vetorizadas de ``g``.
```

- **`Problema.G_u(self, U) -> 'np.ndarray'`** — Função de desempenho no espaço normal padrão: :math:`G(\mathbf{u}) = g(T^{-1}(\mathbf{u}))`.
- **`Problema.d`** — Número de variáveis aleatórias.

### `ResultadoMetodo(metodo: 'str', beta: 'float', pf: 'float', tempo: 'float' = 0.0, n_avaliacoes: 'int' = 0, detalhes: 'dict' = <factory>) -> None` (classe)

```text
Resultado de um método de confiabilidade.

Atributos
---------
metodo : str
beta : float
    Índice de confiabilidade :math:`\beta`.
pf : float
    Probabilidade de falha :math:`p_f`.
tempo : float
    Tempo de execução em segundos.
n_avaliacoes : int
    Número de avaliações da função de desempenho.
detalhes : dict
    Informações próprias de cada método (também acessíveis como atributos,
    ex.: ``res.alfa`` no FORM, ``res.cv_pf`` no Monte Carlo).
```


### `matriz_correlacao(nomes, correlacao) -> 'np.ndarray | None'` (função)

```text
Monta a matriz de correlação a partir de um dicionário ou de uma matriz.

Aceita ``{('c', 'phi'): -0.5}`` (pares não citados = 0) ou uma matriz
(d, d) na ordem das variáveis.
```

## `nucleo.momentos`

Métodos baseados em momentos (capítulo 4): FOSM e estimativas pontuais de Rosenblueth (PEM).

**FOSM** (*first-order second-moment*, método de primeira ordem pela média):
expansão de Taylor de primeira ordem em torno da média,

.. math::
   \mu_g \approx g(\boldsymbol{\mu}), \qquad
   \sigma_g^2 \approx \nabla g^T\, \mathbf{C}\, \nabla g, \qquad
   \beta = \frac{\mu_g}{\sigma_g}

com derivadas por diferenças finitas centrais. Só usa médias, desvios e
correlações: duas variáveis com os mesmos momentos e distribuições diferentes
dão o mesmo β.

**PEM** (*point estimate method*, Rosenblueth, 1975): avalia ``g`` nos
:math:`2^n` pontos :math:`\mu_i \pm \sigma_i`, com pesos

.. math::
   P_{s_1 \dots s_n} = \frac{1}{2^n}\left(1 + \sum_{i<j} s_i s_j \rho_{ij}\right),
   \qquad E[g^m] \approx \sum P\, g^m

Bom quando cada avaliação é cara (Slide, Plaxis) e há poucas variáveis.

Referências: Rosenblueth, E. Point estimates for probability moments. *PNAS*,
72(10), 3812-3814, 1975. Baecher & Christian (2003), cap. 14. U.S. Army Corps
of Engineers. *ETL 1110-2-556*, 1999.

### `fosm(problema: 'Problema', passo: 'float' = 0.0001) -> 'ResultadoMetodo'` (função)

```text
Índice de confiabilidade pelo método de primeira ordem pela média (FOSM).

Parâmetros
----------
problema : Problema
passo : float
    Passo relativo das diferenças finitas: :math:`h_i = \text{passo}\cdot\sigma_i`.

Retorna
-------
ResultadoMetodo
    ``detalhes``: ``media_g``, ``desvio_g``, ``gradiente``, ``contribuicao``
    (parcela de cada variável na variância de g), ``beta_lognormal``
    (quando ``limite > 0``, para g do tipo FS).
```

### `pem(problema: 'Problema') -> 'ResultadoMetodo'` (função)

```text
Índice de confiabilidade pelo método das estimativas pontuais de Rosenblueth (PEM).

Retorna
-------
ResultadoMetodo
    ``detalhes``: ``media_g``, ``desvio_g``, ``assimetria_g``, ``pontos``
    (matriz 2ⁿ × n), ``pesos``, ``valores_g`` e ``beta_lognormal``
    (quando ``limite > 0``).
```

## `nucleo.form`

Método avançado de confiabilidade de primeira ordem (AFORM ou FORM, capítulo 5).

Procura o ponto de projeto :math:`\mathbf{u}^*` — o ponto da superfície de falha
:math:`G(\mathbf{u}) = 0` mais próximo da origem no espaço normal padrão — pelo
algoritmo de Hasofer-Lind-Rackwitz-Fiessler (HL-RF):

.. math::
   \mathbf{u}_{k+1} = \frac{\nabla G(\mathbf{u}_k)^T\mathbf{u}_k - G(\mathbf{u}_k)}
   {\lVert \nabla G(\mathbf{u}_k) \rVert^2}\, \nabla G(\mathbf{u}_k)

.. math::
   \boldsymbol{\alpha} = -\frac{\nabla G(\mathbf{u}^*)}{\lVert \nabla G(\mathbf{u}^*)\rVert},
   \qquad \beta = \boldsymbol{\alpha}^T\mathbf{u}^*, \qquad p_f \approx \Phi(-\beta)

Por padrão usa a versão melhorada (iHL-RF), com busca linear de Armijo sobre a
função mérito :math:`m(\mathbf{u}) = \tfrac12\lVert\mathbf{u}\rVert^2 + c\,|G(\mathbf{u})|`,
que converge em casos nos quais o HL-RF puro oscila.

Fatores de sensibilidade: :math:`\alpha_i < 0` para resistências (aumentar a
variável afasta da falha) e :math:`\alpha_i > 0` para solicitações;
:math:`\alpha_i^2` é a parcela da incerteza devida a cada variável. Com
variáveis correlacionadas, o vetor de importância :math:`\boldsymbol{\gamma}`
(Der Kiureghian, 2005) vale :math:`\boldsymbol{\gamma}^T \propto \boldsymbol{\alpha}^T\mathbf{L}^{-1}`.

Referências: Hasofer, A. M.; Lind, N. C. *J. Eng. Mech. Div. ASCE*, 100(1),
111-121, 1974. Rackwitz, R.; Fiessler, B. *Computers & Structures*, 9(5),
489-494, 1978. Zhang, Y.; Der Kiureghian, A. *Two improved algorithms for
reliability analysis*, IFIP WG 7.5, 1995. Der Kiureghian, A. First- and
second-order reliability methods, in *Engineering Design Reliability
Handbook*, CRC, 2005, cap. 14.

### `form(problema: 'Problema', u0=None, tol: 'float' = 1e-06, tol_u: 'float' = 1e-05, max_iter: 'int' = 100, metodo: 'str' = 'ihlrf', h: 'float' = 1e-05) -> 'ResultadoMetodo'` (função)

```text
Índice de confiabilidade pelo FORM (algoritmo HL-RF ou iHL-RF).

Parâmetros
----------
problema : Problema
u0 : array, opcional
    Ponto inicial no espaço normal padrão (padrão: origem, isto é, as medianas).
tol : float
    Tolerância em :math:`|G(\mathbf{u})| / |G(\mathbf{0})|`.
tol_u : float
    Tolerância na colinearidade entre :math:`\mathbf{u}` e :math:`\boldsymbol{\alpha}`.
max_iter : int
metodo : {'ihlrf', 'hlrf'}
h : float
    Passo das diferenças finitas centrais no espaço normal padrão.

Retorna
-------
ResultadoMetodo
    ``detalhes``: ``u_estrela``, ``x_estrela`` (dict por variável),
    ``alfa``, ``importancia`` (:math:`\alpha_i^2`), ``gama``,
    ``iteracoes``, ``historico_beta``, ``historico_u``, ``historico_G`` e
    ``historico_grad`` (um item por ponto visitado), ``convergiu``.
```

## `nucleo.monte_carlo`

Simulação de Monte Carlo (capítulos 7.3 e 7.4).

.. math::
   \hat p_f = \frac{n_f}{N}, \qquad
   CV(\hat p_f) = \sqrt{\frac{1 - \hat p_f}{N\,\hat p_f}}, \qquad
   N_{\text{necessário}} = \frac{1 - p_f}{CV_{\text{alvo}}^2\, p_f}

O intervalo de confiança da :math:`p_f` é o exato de Clopper-Pearson (binomial),
válido inclusive quando não há falhas. O índice de confiabilidade equivalente é
:math:`\beta = -\Phi^{-1}(\hat p_f)`.

Referências: Ang & Tang (2007), cap. 8; Melchers & Beck (2018), cap. 3;
Clopper, C. J.; Pearson, E. S. *Biometrika*, 26(4), 404-413, 1934.

### `beta_de_pf(pf: 'float') -> 'float'` (função)

```text
Índice de confiabilidade equivalente :math:`\beta = -\Phi^{-1}(p_f)`.
```

### `intervalo_clopper_pearson(n_falhas: 'int', n: 'int', confianca: 'float' = 0.95)` (função)

```text
Intervalo de confiança exato (Clopper-Pearson) para a :math:`p_f`.
```

### `monte_carlo(problema: 'Problema', n: 'int' = 100000, rng=None, lote: 'int' = 100000, cv_alvo: 'float | None' = None, n_max: 'int' = 10000000, metodo_amostragem: 'str' = 'mc', confianca: 'float' = 0.95, guardar_g: 'bool' = False, pontos_convergencia: 'int' = 200) -> 'ResultadoMetodo'` (função)

```text
Estima a probabilidade de falha por simulação de Monte Carlo.

Parâmetros
----------
problema : Problema
n : int
    Número de simulações (mínimo, se ``cv_alvo`` for dado).
rng : int ou numpy.random.Generator, opcional
    Semente para resultados reprodutíveis.
lote : int
    Simulações por lote (controla a memória).
cv_alvo : float, opcional
    Se dado, continua simulando em lotes até :math:`CV(\hat p_f) \le` ``cv_alvo``
    ou até ``n_max``.
metodo_amostragem : {'mc', 'lhs'}
confianca : float
    Nível do intervalo de confiança da :math:`p_f`.
guardar_g : bool
    Guarda os valores de ``g`` (para histograma); cuidado com a memória.

Retorna
-------
ResultadoMetodo
    ``detalhes``: ``n_falhas``, ``cv_pf``, ``ic`` (intervalo de confiança),
    ``media_g``, ``desvio_g``, ``convergencia`` (dicionário com ``n``,
    ``pf`` e ``cv`` acumulados), ``n_necessario_cv10`` e, se pedido, ``g``.
```

### `n_necessario(pf: 'float', cv_alvo: 'float' = 0.1) -> 'int'` (função)

```text
Número de simulações para estimar ``pf`` com o CV desejado.
```

## `nucleo.importancia`

Amostragem por importância (capítulo 7.5).

As amostras são sorteadas de uma normal centrada no ponto de projeto
:math:`\mathbf{u}^*` (obtido pelo FORM), onde as falhas são frequentes, e
corrigidas pelo peso :math:`w = \varphi(\mathbf{v}) / h(\mathbf{v})`:

.. math::
   \hat p_f = \frac{1}{N}\sum_{k=1}^{N} I[G(\mathbf{v}_k) < 0]\, w(\mathbf{v}_k),
   \qquad w(\mathbf{v}) = \exp\left(-\mathbf{v}^T\mathbf{u}^* + \tfrac12\lVert\mathbf{u}^*\rVert^2\right)

Para :math:`p_f \le 10^{-4}` reduz o número de simulações em ordens de grandeza
em relação ao Monte Carlo simples, sem o erro de modelo do FORM.

Com vários modos de falha, ``u_centro`` pode ser uma matriz (k, d), um ponto de projeto por linha. A
densidade de amostragem é a média das k normais, e o peso fica
:math:`w = [\tfrac1k\sum_j \exp(\mathbf{v}^T\mathbf{u}_j^* - \tfrac12\lVert\mathbf{u}_j^*\rVert^2)]^{-1}`.

Referências: Melchers & Beck (2018), cap. 3; Rubinstein, R. Y.; Kroese, D. P.
*Simulation and the Monte Carlo Method*, 3ª ed., Wiley, 2016.

### `amostragem_importancia(problema: 'Problema', n: 'int' = 10000, u_centro=None, rng=None, lote: 'int' = 100000, pontos_convergencia: 'int' = 200) -> 'ResultadoMetodo'` (função)

```text
Probabilidade de falha por amostragem por importância no espaço normal padrão.

Parâmetros
----------
problema : Problema
n : int
    Número de simulações.
u_centro : array, opcional
    Centro da densidade de amostragem, ou matriz (k, d) com vários centros. Padrão: ponto de projeto do FORM
    (executado aqui; suas avaliações entram na contagem).
rng : int ou numpy.random.Generator, opcional

Retorna
-------
ResultadoMetodo
    ``detalhes``: ``cv_pf``, ``ic`` (95 %, aproximação normal),
    ``u_centro``, ``convergencia``.
```

## `nucleo.sistemas`

Confiabilidade de sistemas (capítulo 1).

* **Série**: o sistema falha se *qualquer* modo falhar, :math:`F = \bigcup F_i`.
* **Paralelo**: o sistema falha só se *todos* falharem, :math:`F = \bigcap F_i`.

Limites para o sistema em série:

.. math::
   \max_i p_i \le p_f \le \min\left(1, \textstyle\sum p_i\right) \quad\text{(Boole, qualquer dependência)}

.. math::
   \max_i p_i \le p_f \le 1 - \textstyle\prod (1 - p_i) \quad\text{(Cornell, modos positivamente correlacionados)}

e os limites bimodais de Ditlevsen, com :math:`p_{ij} = P(F_i \cap F_j)` e modos
em ordem decrescente de probabilidade:

.. math::
   p_1 + \sum_{i=2}^{m}\max\left(0,\; p_i - \sum_{j<i} p_{ij}\right) \le p_f \le
   \sum_i p_i - \sum_{i=2}^{m} \max_{j<i} p_{ij}

Com modos linearizados pelo FORM, :math:`\rho_{ij} = \boldsymbol{\alpha}_i^T\boldsymbol{\alpha}_j`
e :math:`p_{ij} = \Phi_2(-\beta_i, -\beta_j; \rho_{ij})`.

Para o sistema em paralelo: :math:`\prod p_i \le p_f \le \min p_i` (modos
positivamente correlacionados) e :math:`\max(0, \sum p_i - (m-1)) \le p_f \le \min p_i`
(qualquer dependência).

Referências: Cornell, C. A. Bounds on the reliability of structural systems.
*J. Struct. Div. ASCE*, 93(1), 171-200, 1967. Ditlevsen, O. Narrow reliability
bounds for structural systems. *J. Struct. Mech.*, 7(4), 453-472, 1979.
Ang & Tang (2007), cap. 6.

### `correlacao_modos(resultados_form) -> 'np.ndarray'` (função)

```text
Correlação entre modos de falha pelo FORM: :math:`\rho_{ij} = \boldsymbol{\alpha}_i^T\boldsymbol{\alpha}_j`.

Os modos devem usar as mesmas variáveis, na mesma ordem.
```

### `g_paralelo(*funcoes)` (função)

```text
Função de desempenho de um sistema em paralelo: :math:`g = \max_i g_i`.
```

### `g_serie(*funcoes)` (função)

```text
Função de desempenho de um sistema em série: :math:`g = \min_i g_i`.

Cada ``g_i`` recebe argumentos nomeados; o resultado pode ser usado em
:func:`nucleo.analisar` com Monte Carlo ou amostragem por importância.
```

### `paralelo(pfs=None, betas=None, correlacao=None) -> 'dict'` (função)

```text
Probabilidade de falha de um sistema em paralelo e seus limites.

Retorna
-------
dict
    ``independentes`` (:math:`\prod p_i`), ``positivos`` (limites para modos
    positivamente correlacionados), ``qualquer`` (limites sem hipótese) e,
    com ``correlacao``, ``primeira_ordem`` = :math:`\Phi_m(-\boldsymbol{\beta}; \mathbf{R})`.
```

### `phi2(a: 'float', b: 'float', rho: 'float') -> 'float'` (função)

```text
CDF normal bivariada padrão :math:`\Phi_2(a, b; \rho) = P(Z_1 \le a, Z_2 \le b)`.

Integração unidimensional precisa também para probabilidades muito pequenas.
```

### `serie(pfs=None, betas=None, correlacao=None) -> 'dict'` (função)

```text
Probabilidade de falha de um sistema em série e seus limites.

Parâmetros
----------
pfs : lista de float, opcional
    Probabilidades de falha dos modos.
betas : lista de float, opcional
    Índices de confiabilidade dos modos (alternativa a ``pfs``).
correlacao : array (m, m), opcional
    Correlação entre os modos (ex.: :func:`correlacao_modos`). Com ela,
    calcula os limites de Ditlevsen e a estimativa de primeira ordem
    :math:`1 - \Phi_m(\boldsymbol{\beta}; \mathbf{R})`.

Retorna
-------
dict
    ``independentes``, ``boole``, ``cornell`` e, se houver correlação,
    ``ditlevsen`` e ``primeira_ordem``.
```

## `nucleo.fs_probabilistico`

Fator de segurança probabilístico de Aoki: fórmulas fechadas (capítulo 8 e literatura brasileira).

Resistência R e solicitação S independentes, com coeficientes de variação (CV)
:math:`v_R` e :math:`v_S` e fator de segurança médio :math:`FS = \mu_R/\mu_S`:

.. math::
   \beta_{normal} = \frac{1 - 1/FS}{\sqrt{v_R^2 + (v_S/FS)^2}} \qquad
   \beta_{lognormal} = \frac{\ln\left(FS\sqrt{\dfrac{1+v_S^2}{1+v_R^2}}\right)}
   {\sqrt{\ln\left[(1+v_R^2)(1+v_S^2)\right]}}

Referências: Barros et al. (2010); Batista, Rubatino e Duarte (2022); Ang e Tang (2007);
curso, capítulos 8.1 e 8.2.

### `Decomposicao(fs: 'float', gama_S: 'float', gama_R: 'float', gama_f_gama_m: 'float') -> None` (classe)

```text
Decomposição do fator de segurança (FS) em fatores parciais (Barros et al., 2010).
```

- **`Decomposicao.fs_caracteristico`** — Fator de segurança característico Rk/Sk, igual a γf·γm.

### `beta_fs(fs, vR, vS, distribuicao: 'str' = 'lognormal')` (função)

```text
Índice de confiabilidade β a partir do fator de segurança (FS) médio. Aceita vetores.

>>> round(float(beta_fs(2.08, 0.117, 0.081, 'normal')), 2)
4.21
```

### `cv_carga_total(razao_ql_qd: 'float', cv_qd: 'float', cv_ql: 'float') -> 'float'` (função)

```text
CV da carga total Q = QD + QL, com QD e QL independentes (curso, 8.1).

>>> round(cv_carga_total(0.2, 0.07, 0.29), 3)
0.076
```

### `cv_produto(*cvs) -> 'float'` (função)

```text
CV exato do produto de variáveis independentes: :math:`\sqrt{\prod(1+v_i^2) - 1}`.
```

### `decompor_fs(fs: 'float', vR: 'float', vS: 'float') -> 'Decomposicao'` (função)

```text
Separa FS em :math:`(\gamma_S\gamma_R)(\gamma_f\gamma_m)` com quantis de 5% da normal.

:math:`\gamma_S = 1 + 1{,}645 v_S` e :math:`\gamma_R = 1/(1 - 1{,}645 v_R)`. Com
:math:`v_R \ge 0{,}608` a resistência característica normal não é positiva.
```

### `fs_para_beta(beta: 'float', vR: 'float', vS: 'float', distribuicao: 'str' = 'lognormal') -> 'float'` (função)

```text
Fator de segurança (FS) médio necessário para atingir β.

Normal: :math:`FS = [1 + \beta\sqrt{v_S^2 + v_R^2 - \beta^2 v_S^2 v_R^2}]/(1 - \beta^2 v_R^2)`.
Devolve infinito se :math:`\beta v_R \ge 1`: na normal nenhum FS atinge esse β.
```

### `pf_fs(fs, vR, vS, distribuicao: 'str' = 'lognormal')` (função)

```text
Probabilidade de falha :math:`p_f = \Phi(-\beta)`.
```

## `nucleo.cenarios`

Monte Carlo de cenários para qualquer fórmula de fator de segurança (Fase 4).

O motor recebe uma função que devolve um ou mais fatores de segurança (FS), as entradas (número fixo ou
:class:`~nucleo.distribuicoes.Variavel`), as correlações e os cenários. Todos os cenários usam as **mesmas**
normais padrão sorteadas, então a diferença entre eles vem só do cenário.

Para cada cenário e cada verificação:

1. começa com ``n_inicial`` simulações e aumenta até :math:`CV(\hat p_f) \le` ``cv_alvo``;
2. se isso exigir mais que ``n_max`` simulações, troca para amostragem por importância centrada no ponto de projeto
   do FORM (um centro por modo de falha, no conjunto);
3. guarda a distribuição do FS, a probabilidade de FS < 1 (pf) e a de FS menor que o mínimo da norma;
4. mede a sensibilidade: tornado entre os quantis de 10% e 90% e correlação de postos de Spearman.

### `Cenario(nome: 'str', mudancas: 'list' = <factory>) -> None` (classe)

```text
Nome e lista de mudanças ``(entrada, ação, valor)`` sobre o caso base.

Ações: ``fixar`` (valor certo), ``media`` (nova média, mesmo CV), ``vezes`` (multiplica a média, mesmo CV) e
``cv`` (novo coeficiente de variação). Nas entradas fixas, ``media`` e ``vezes`` mudam o valor.
```

- **`Cenario.aplicar(self, entradas: 'dict') -> 'dict'`** — Entradas do cenário.

### `Motor(funcao, entradas: 'dict', saidas: 'dict', correlacao: 'dict | None' = None, limites: 'dict | None' = None, semente: 'int' = 2026, n_inicial: 'int' = 10000, n_max: 'int' = 500000, cv_alvo: 'float' = 0.1)` (classe)

```text
Monte Carlo de cenários.

Parâmetros
----------
funcao : callable
    Recebe as entradas por nome (vetores ou números) e devolve ``{verificação: FS}``.
entradas : dict
    ``{nome: número ou Variavel}``.
saidas : dict
    ``{verificação: FS mínimo da norma ou None}``, com as chaves devolvidas por ``funcao``.
correlacao : dict, opcional
    ``{('c', 'phi'): -0.5}``. Pares com entrada fixa são ignorados.
limites : dict, opcional
    ``{nome: (mínimo, máximo)}`` físicos. Amostras fora são levadas ao limite e contadas em ``cortes``.

Exemplos
--------
>>> m = Motor(lambda R, S: {'FS': R / S}, {'R': Variavel('lognormal', 1200, 0.3), 'S': 600.0}, {'FS': 2.0})
>>> base, forte = m.simular([Cenario('Solo melhor', [('R', 'vezes', 1.5)])])
>>> bool(forte.saidas['FS'].pf < base.saidas['FS'].pf)
True
```

- **`Motor.avaliar(self, entradas: 'dict') -> 'dict'`** — FS de cada verificação para um conjunto de valores, com o conjunto quando há mais de uma.
- **`Motor.simular(self, cenarios=(), nome_base: 'str' = 'Caso base') -> 'list[ResultadoCenario]'`** — Roda o caso base e os cenários. O primeiro item da lista é o caso base.

### `ResultadoCenario(nome: 'str', entradas: 'dict', saidas: 'dict', X: 'dict', z: 'dict', n: 'int', cortes: 'dict') -> None` (classe)

```text
Resultados de um cenário, uma :class:`ResultadoSaida` por verificação.
```


### `ResultadoSaida(nome: 'str', fs_min: 'float | None', fs_medios: 'float', amostra: 'np.ndarray', media: 'float', desvio: 'float', q05: 'float', q95: 'float', pf: 'float', cv_pf: 'float', ic: 'tuple', metodo: 'str', n: 'int', falhas: 'int', p_norma: 'float | None', tornado: 'list', postos: 'dict', convergencia: 'dict', avisos: 'list') -> None` (classe)

```text
Resultado de uma verificação (um FS) em um cenário.
```

- **`ResultadoSaida.beta`** — Índice de confiabilidade :math:`\beta = -\Phi^{-1}(p_f)`.

## `nucleo.formula`

Fórmula escrita pelo usuário, avaliada com segurança e em vetores.

Aceita atribuições intermediárias, uma por linha, e uma expressão final (ou ``FS = ...``)::

    q = (G + Q) / (B * L)
    FS = qu / q

Só entram operações aritméticas, comparações e as funções de :data:`FUNCOES`. Nada de atributos,
índices, importações ou chamadas a outros nomes. ``^`` é potência. Decimal com vírgula é aceito se
os argumentos das funções forem separados por ponto e vírgula.

### `Formula(texto: 'str')` (classe)

```text
Fórmula compilada. ``f.variaveis`` lista as entradas; ``f(**valores)`` avalia.

>>> f = Formula("S = G + Q\nR / S")
>>> f.variaveis
['G', 'Q', 'R']
>>> float(f(R=300, G=100, Q=50))
2.0
```

- **`Formula.avaliar(self, **valores) -> 'dict'`** — Todos os valores intermediários e o resultado, na chave ``FS``.

## `nucleo.comparador`

Comparador de métodos de confiabilidade (Fase 5, capítulos 4 e 5).

Resolve o mesmo problema pelo método de primeira ordem pela média (FOSM), pelas estimativas pontuais de
Rosenblueth (PEM), pelo método avançado de primeira ordem (FORM) e por Monte Carlo, e mede o erro e o custo de cada um.

**Referência.** É a simulação de Monte Carlo. Quando a falha é rara demais para a contagem direta, a referência passa
a ser a amostragem por importância, conferida contra a contagem direta.

**De onde vem o erro do FOSM.** A diferença para a referência é separada em três parcelas, com a ajuda de um FORM
auxiliar em que todas as variáveis são trocadas por normais de mesma média e mesmo desvio:

.. math::
   \beta_{FOSM} - \beta_{ref} = \underbrace{(\beta_{FOSM} - \beta_{FORM}^{normal})}_{\text{linearizar na média}}
   + \underbrace{(\beta_{FORM}^{normal} - \beta_{FORM})}_{\text{ignorar a distribuição}}
   + \underbrace{(\beta_{FORM} - \beta_{ref})}_{\text{curvatura da superfície de falha}}

**Fatores parciais (capítulo 9).** Com o ponto de projeto :math:`\mathbf{x}^*`, o fator de cada variável é
:math:`\gamma_i = x_i^*/x_{n,i}`, e :math:`g(\gamma_1 x_{n,1}, \dots, \gamma_n x_{n,n}) = 0`.

### `Comparacao(problema: 'Problema', linhas: 'list', fosm: 'ResultadoMetodo', pem: 'ResultadoMetodo | None', form: 'ResultadoMetodo | None', monte_carlo: 'ResultadoMetodo', referencia: 'ResultadoMetodo', ic_beta: 'tuple', parcelas: 'dict | None', tolerancia: 'float', avisos: 'list' = <factory>) -> None` (classe)

```text
Resultado de :func:`comparar`.
```

- **`Comparacao.tabela(self) -> 'str'`** — Tabela de texto.

### `FatorParcial(nome: 'str', papel: 'str', nominal: 'float', projeto: 'float', fator: 'float', divisor: 'float', tangente: 'bool' = False) -> None` (classe)

```text
Fator parcial de uma variável, tirado do ponto de projeto.
```


### `Forma(nome: 'str', fosm: 'float | None', pem: 'float | None', form: 'float | None', iteracoes: 'int | None') -> None` (classe)

```text
β de cada método para um modo de escrever a mesma falha. ``None`` quando não dá para calcular.
```


### `Linha(chave: 'str', metodo: 'str', beta: 'float | None', pf: 'float | None', n_avaliacoes: 'int', erro_beta: 'float | None' = None, erro_pf: 'float | None' = None, no_intervalo: 'bool | None' = None, suficiente: 'bool | None' = None, aviso: 'str' = '') -> None` (classe)

```text
Um método na tabela comparativa.
```


### `comparar(problema: 'Problema', tolerancia: 'float' = 0.1, algoritmo: 'str' = 'hlrf', semente: 'int' = 2026, cv_alvo: 'float' = 0.02, n_inicial: 'int' = 200000, n_max: 'int' = 2000000, modos=()) -> 'Comparacao'` (função)

```text
Resolve o problema pelos quatro métodos e mede erro e custo.

Parâmetros
----------
problema : Problema
tolerancia : float
    Diferença aceita no índice de confiabilidade (β) para chamar o método de suficiente.
algoritmo : {'hlrf', 'ihlrf'}
    Algoritmo do FORM. O ``hlrf`` passa para o ``ihlrf`` se não convergir.
semente : int
cv_alvo : float
    Coeficiente de variação (CV) da pf de referência.
n_inicial, n_max : int
    Simulações de Monte Carlo. Se ``n_max`` não bastar, a referência é a amostragem por importância.
modos : list[Problema]
    Modos de falha isolados, quando ``problema`` é o conjunto deles. Cada ponto de projeto vira um centro
    da amostragem por importância.

Exemplos
--------
>>> p = Problema(lambda R, S: R - S, {'R': Variavel('lognormal', 500, 0.30), 'S': Variavel('lognormal', 350, 0.25)})
>>> c = comparar(p)
>>> [round(c[k].beta, 3) for k in ('fosm', 'form')]
[0.864, 0.898]
```

### `comparar_formas(variaveis: 'dict', formas: 'dict', correlacao=None) -> 'list[Forma]'` (função)

```text
Resolve a mesma falha escrita de vários modos.

``formas`` é ``{nome: g}``, com falha em ``g < 0`` em todas. O FOSM e o PEM mudam com a escrita; o FORM não,
porque só enxerga a superfície de falha.

>>> v = {'R': Variavel('lognormal', 500, 0.30), 'S': Variavel('lognormal', 350, 0.25)}
>>> f = comparar_formas(v, {'R - S': lambda R, S: R - S, 'R/S - 1': lambda R, S: R / S - 1})
>>> [(round(x.fosm, 3), round(x.form, 3)) for x in f]
[(0.864, 0.898), (0.768, 0.898)]
```

### `fatores_parciais(problema: 'Problema', resultado: 'ResultadoMetodo', nominais: 'dict | None' = None, angulos=()) -> 'list[FatorParcial]'` (função)

```text
Converte o ponto de projeto do FORM em fatores parciais :math:`\gamma_i = x_i^*/x_{n,i}`.

Parâmetros
----------
nominais : dict, opcional
    Valores nominais ou característicos. Padrão: a média de cada variável.
angulos : iterável
    Variáveis em graus cujo fator se aplica à tangente, como o ângulo de atrito.
```

### `pf_exata_R_S(R: 'Variavel', S: 'Variavel', n: 'int' = 40001) -> 'float'` (função)

```text
Probabilidade exata de R < S, com R e S independentes: :math:`\int F_R(s)\,f_S(s)\,ds`, integrada em z.
```

### `superficie_2d(problema: 'Problema', i: 'int' = 0, j: 'int' = 1, u_fixo=None, alcance: 'float' = 4.0, n: 'int' = 161) -> 'dict'` (função)

```text
Malha de G no plano (u_i, u_j) do espaço normal padrão, com as outras coordenadas em ``u_fixo``.

Retorna ``x``, ``y`` (eixos) e ``G`` (n × n). Com mais de duas variáveis, passe o ponto de projeto em ``u_fixo``:
o corte contém o ponto de projeto, que continua sendo o mais próximo da origem dentro dele.
```

## `nucleo.inverso`

Projeto inverso por confiabilidade e decisão por custo e risco (Fase 7A e 7B).

O problema direto calcula β de uma geometria. O inverso procura a menor geometria :math:`x` com

.. math::
   \beta(x) \ge \beta_{alvo}

por varredura (acha o intervalo) e bisseção (acha o ponto). A varredura vem antes porque β pode cair
quando a ponta passa para uma camada mais fraca; a bisseção sozinha poderia parar no cruzamento errado.

Custo total esperado, com custo inicial :math:`C_0` e custo da falha :math:`C_f`:

.. math::
   E[C] = C_0(x) + p_f(x)\, C_f

Referências: Ang, A. H-S.; Tang, W. H. *Probability Concepts in Engineering*, 2. ed., Wiley, 2007.
Zhang, J. *Probability analysis in civil engineering*, capítulos 5 e 8.

### `Raiz(exato: 'float | None', adotado: 'float | None', recuos: 'list', iteracoes: 'list') -> None` (classe)

```text
Menor geometria que atende ao alvo.
```


### `conferir(problema: 'Problema', n: 'int' = 1000000, semente: 'int' = 1) -> 'ResultadoMetodo'` (função)

```text
Confere o FORM por simulação: Monte Carlo ou, com pf abaixo de 1 em 10 mil, amostragem por importância.
```

### `custo_esperado(custo_inicial, pf, custo_falha)` (função)

```text
Custo total esperado, :math:`C_0 + p_f C_f`. Aceita vetores.
```

### `menor_que_atende(f, alvo: 'float', candidatos, valores=None, tol: 'float' = 0.01) -> 'Raiz'` (função)

```text
Menor ``x`` com ``f(x) >= alvo``.

``candidatos`` são as geometrias de obra, em ordem crescente (ex.: a cada 0,5 m). ``tol`` é a
precisão da bisseção, na unidade de ``x``.

>>> r = menor_que_atende(lambda L: 0.2 * L, 3.09, np.arange(5, 30, .5))
>>> r.adotado, round(r.exato, 2)
(15.5, 15.45)
```

## `nucleo.analise`

Ponto de entrada único: :func:`analisar` roda vários métodos e compara.

### `Resultado(problema: 'Problema', metodos: 'dict')` (classe)

```text
Resultados de :func:`analisar`, um por método.

Acesso: ``res['form']``, ``res.form``, ``res.metodos`` (dict) ou iteração.
```

- **`Resultado.dataframe(self)`** — Mesma tabela como ``pandas.DataFrame`` (requer pandas).
- **`Resultado.tabela(self) -> 'str'`** — Tabela de texto com β, pf, avaliações de g e tempo de cada método.

### `analisar(g, variaveis: 'dict', metodos=('fosm', 'pem', 'form', 'monte_carlo'), correlacao=None, limite: 'float' = 0.0, semente=None, opcoes: 'dict | None' = None, vetorizada: 'bool | None' = None) -> 'Resultado'` (função)

```text
Analisa a confiabilidade de ``g`` por vários métodos.

Parâmetros
----------
g : callable
    Função de desempenho, ex. ``lambda R, S: R - S``. Os nomes dos argumentos
    devem ser as chaves de ``variaveis``. Falha quando ``g < limite``.
variaveis : dict[str, Variavel]
metodos : sequência de str
    Entre ``'fosm'``, ``'pem'``, ``'form'``, ``'monte_carlo'`` e ``'importancia'``.
correlacao : dict ou array, opcional
    Ex.: ``{('c', 'phi'): -0.5}``.
limite : float
    0 para margem de segurança; 1 se ``g`` for um fator de segurança (FS).
semente : int, opcional
    Semente dos métodos de simulação (resultados reprodutíveis).
opcoes : dict, opcional
    Argumentos extras por método, ex. ``{'monte_carlo': {'n': 10**6}}``.
vetorizada : bool, opcional
    Ver :class:`nucleo.problema.FuncaoDesempenho`.

Retorna
-------
Resultado

Exemplos
--------
>>> from nucleo import Variavel, analisar
>>> R = Variavel('normal', media=1200, cv=0.30)
>>> S = Variavel('normal', media=600, cv=0.10)
>>> res = analisar(lambda R, S: R - S, {'R': R, 'S': S}, metodos=['fosm', 'form'])
>>> print(f"{res['form'].beta:.4f}")
1.6440
```

## `nucleo.graficos`

Gráficos de apoio (requer matplotlib): convergência da simulação e sensibilidade do FORM.

### `grafico_convergencia(resultado, arquivo: 'str | None' = None, ax=None)` (função)

```text
Curva de convergência da :math:`\hat p_f` com a faixa de ±2 desvios padrão.

Serve para Monte Carlo e amostragem por importância. Salva em ``arquivo``
(PNG, PDF, SVG) se informado. Retorna o eixo do matplotlib.
```

### `grafico_sensibilidade(resultado_form, arquivo: 'str | None' = None, ax=None)` (função)

```text
Barras com os fatores de sensibilidade :math:`\alpha_i^2` do FORM (em %).
```
