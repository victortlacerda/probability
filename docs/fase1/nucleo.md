# nucleo — biblioteca central de confiabilidade (Fase 1)

Pacote Python que recebe uma **função de desempenho** (margem de segurança) e
**variáveis aleatórias** e devolve a **probabilidade de falha (pf)** e o
**índice de confiabilidade (β)** por vários métodos. Os apps das fases
seguintes usam este pacote.

$$
g = R - S, \qquad \text{falha} \iff g < 0, \qquad
\beta = \frac{\mu_R - \mu_S}{\sqrt{\sigma_R^2 + \sigma_S^2}}, \qquad p_f = \Phi(-\beta)
$$

(a fórmula de β acima vale para R e S normais e independentes.)

## Instalação

Dois cliques em **`instalar.bat`** ou, no terminal, na raiz do repositório:

```bash
pip install -e .[dev]      # pacote + pytest, matplotlib e pandas
pip install -e .           # só o pacote (numpy e scipy)
```

Depois: **`rodar_testes.bat`**, **`rodar_exemplos.bat`** e **`gerar_docs.bat`**.

## Uso

```python
from nucleo import Variavel, analisar

R = Variavel('lognormal', media=1200, cv=0.30)   # resistência da estaca, kN
S = Variavel('normal', media=600, cv=0.10)       # carga no topo, kN
res = analisar(lambda R, S: R - S, {'R': R, 'S': S},
               metodos=['fosm', 'pem', 'form', 'monte_carlo'])
print(res.tabela())  # β, pf e tempo de cada método
```

Saída (semente 2026, 10⁶ simulações; pf exata por integração numérica = 1,7191·10⁻²):

```
Método                              β          pf   aval. g  tempo (s)  observação
FOSM                           1.6440  5.0089e-02         5      0.001  μg=600; σg=365
PEM (Rosenblueth)              1.6440  5.0089e-02         4      0.000  μg=600; σg=365
FORM                           2.1028  1.7740e-02        35      0.004  6 iterações
Monte Carlo                    2.1156  1.7189e-02   1000000      0.253  CV(pf)=0.008; IC95%=[1.694e-02, 1.745e-02]
Amostragem por importância     2.1158  1.7180e-02     10000      0.003  CV(pf)=0.016; IC95%=[1.665e-02, 1.771e-02]
```

O método de primeira ordem pela média (FOSM) e o método das estimativas
pontuais (PEM) só usam média e desvio padrão, por isso não "veem" que a
resistência é lognormal e superestimam a pf quase três vezes neste caso.

Outros recursos:

```python
# Correlação entre coesão efetiva (c') e ângulo de atrito efetivo (φ'); g devolve o fator de segurança (FS)
res = analisar(FS, variaveis, limite=1.0, correlacao={('c', 'phi'): -0.5},
               metodos=['form', 'monte_carlo', 'importancia'], semente=7,
               opcoes={'monte_carlo': {'n': 2_000_000, 'cv_alvo': 0.02}})
res.form.x_estrela, res.form.alfa, res.form.importancia, res.form.gama
res.monte_carlo.cv_pf, res.monte_carlo.ic, res.monte_carlo.convergencia

from nucleo import ajustar, tabela_ajuste           # ajuste de distribuições
print(tabela_ajuste(ajustar(dados, bootstrap=200)))

from nucleo import serie, paralelo, correlacao_modos, g_serie   # sistemas
serie(betas=[f1.beta, f2.beta], correlacao=correlacao_modos([f1, f2]))

from nucleo.graficos import grafico_convergencia, grafico_sensibilidade
grafico_convergencia(res.monte_carlo, 'convergencia.png')
```

Se a função `g` só aceitar números (ex.: chama o Slide ou o Plaxis), o pacote
detecta e avalia ponto a ponto; `n_avaliacoes` mostra o custo de cada método.

## O que cada módulo faz (passo a passo do roteiro)

| Passo | Módulo | Conteúdo |
|---|---|---|
| 1 | `distribuicoes.py` | Normal, lognormal, uniforme, triangular, gama, Weibull, Gumbel e beta criadas a partir da média e do coeficiente de variação (CV) |
| 2 | `ajuste.py` | Máxima verossimilhança (MLE), testes de Kolmogorov-Smirnov (KS) e Anderson-Darling (AD), critério de Akaike (AIC), valores-p por *bootstrap* paramétrico |
| 3 | `amostragem.py`, `transformacao.py` | Transformada inversa; Cholesky + transformação de Nataf para variáveis correlacionadas não normais; hipercubo latino (LHS) |
| 4 | `monte_carlo.py` | pf = falhas / simulações, CV da pf, intervalo de Clopper-Pearson, curva de convergência, parada por CV-alvo |
| 5 | `importancia.py` | Amostragem por importância centrada no ponto de projeto |
| 6 | `momentos.py` (`fosm`) | Método de primeira ordem pela média (FOSM), derivadas numéricas, contribuição de cada variável |
| 7 | `momentos.py` (`pem`) | Estimativas pontuais de Rosenblueth (PEM), 2ⁿ pontos, pesos com correlação |
| 8 | `form.py` | FORM por HL-RF e iHL-RF (busca linear de Armijo): ponto de projeto, β, fatores α e vetor γ |
| 9 | `sistemas.py` | Série e paralelo: limites de Boole, Cornell e Ditlevsen; estimativa de primeira ordem |
| 10 | `testes/` | 89 testes automáticos, incluindo 21 casos de referência do curso, da prova e de artigos |

Referência completa de cada função: [`docs/API.md`](../API.md) (gerada das
docstrings por `gerar_docs.py`).

## Equações principais

**Lognormal a partir de média e CV** (V = CV):

$$
\zeta = \sqrt{\ln(1 + V^2)}, \qquad \lambda = \ln \mu - \tfrac{1}{2}\zeta^2
$$

**Transformação de Nataf** e Cholesky:

$$
z_i = \Phi^{-1}\!\left(F_i(x_i)\right), \qquad \mathbf{R}_0 = \mathbf{L}\mathbf{L}^T, \qquad \mathbf{u} = \mathbf{L}^{-1}\mathbf{z}
$$

**Monte Carlo**:

$$
\hat p_f = \frac{n_f}{N}, \qquad CV(\hat p_f) = \sqrt{\frac{1 - \hat p_f}{N \hat p_f}}
$$

**Amostragem por importância** (densidade normal centrada em u*):

$$
\hat p_f = \frac{1}{N}\sum_k I[G(\mathbf{v}_k) < 0]\, \exp\!\left(-\mathbf{v}_k^T\mathbf{u}^* + \tfrac12\lVert\mathbf{u}^*\rVert^2\right)
$$

**FOSM**:

$$
\mu_g \approx g(\boldsymbol\mu), \qquad \sigma_g^2 \approx \nabla g^T \mathbf{C}\, \nabla g, \qquad \beta = \mu_g/\sigma_g
$$

**PEM de Rosenblueth**:

$$
P_{s_1\dots s_n} = \frac{1}{2^n}\Big(1 + \sum_{i<j} s_i s_j \rho_{ij}\Big), \qquad E[g^m] \approx \sum P\, g^m(\mu \pm \sigma)
$$

**FORM (HL-RF)**:

$$
\mathbf{u}_{k+1} = \frac{\nabla G_k^T \mathbf{u}_k - G_k}{\lVert\nabla G_k\rVert^2}\nabla G_k, \qquad
\boldsymbol\alpha = -\frac{\nabla G}{\lVert\nabla G\rVert}, \qquad \beta = \boldsymbol\alpha^T\mathbf{u}^*
$$

**Sistemas em série (Ditlevsen)**, com
$p_{ij} = \Phi_2(-\beta_i, -\beta_j; \boldsymbol\alpha_i^T\boldsymbol\alpha_j)$:

$$
p_1 + \sum_{i\ge2}\max\Big(0,\, p_i - \sum_{j<i} p_{ij}\Big) \le p_f \le \sum_i p_i - \sum_{i\ge2}\max_{j<i} p_{ij}
$$

## Como os testes verificam cada método

* **Soluções fechadas**: R − S com normais (com e sem correlação) e com
  lognormais — FOSM, PEM e FORM com erro < 10⁻⁶; Monte Carlo e amostragem por
  importância dentro de ±3 desvios padrão.
* **Integração numérica**: pf exata do exemplo da interface (R lognormal, S normal).
* **FORM contra otimizador independente** (SLSQP do SciPy, vários pontos de
  partida) em três funções não lineares, incluindo talude infinito com c' e φ'
  correlacionados.
* **Normal × lognormal com a mesma média e o mesmo desvio padrão**: FOSM e PEM
  dão o mesmo β; FORM e Monte Carlo mostram a diferença.
* **Nataf**: correlação equivalente comparada com a solução fechada das lognormais.
* **Sistemas**: limites de Ditlevsen e estimativa de primeira ordem contra Monte Carlo.
* **Casos de referência** (`testes/casos_referencia.json`): 21 casos dos capítulos
  4, 5 e 7 do curso, da prova, de Barros et al. (2010) e de Batista, Rubatino e
  Duarte (2022), que o roteiro cita como Rubatino et al. (2020).

### Casos em que o teste não usa o valor do slide

| Caso | Slide (β) | Correto (β) | Motivo |
|---|---|---|---|
| 4.2, polinômio | 1,134 | 0,866 | derivada em x₁ vale 4 na média, não 3 |
| 4.2, sapata (FOSM) | 0,964 | 1,041 | o slide deriva com passo de 1° |
| 4.3, sapata (PEM) | 1,232 | 1,211 | qu(6 kPa; 27°) = 499,41 kPa, não 517,20 |
| 5.1, ln R − ln S (FOSM) | 0,93 | 0,913 | o slide mistura média aproximada e desvio exato |
| 5.4, sapata (FORM) | 2,829 | 2,672 | o Solver parou antes do mínimo |
| 5.4, estaca (FORM) | 2,858 | 2,714 | λ da lognormal calculado errado na planilha |

## Limitações conhecidas

* O PEM implementado é o de Rosenblueth simétrico (2ⁿ pontos); não usa a
  assimetria das variáveis.
* O FORM usa diferenças finitas centrais (2n + 1 avaliações de g por iteração).
  Para g caro (Plaxis), prefira PEM ou FOSM, ou uma superfície de resposta (fase futura).
* Correlações fortes entre marginais muito assimétricas podem ser
  inalcançáveis pela transformação de Nataf; o pacote avisa com a faixa possível.

## Referências

* Ang, A. H-S.; Tang, W. H. *Probability Concepts in Engineering*. 2ª ed. Wiley, 2007.
* Baecher, G. B.; Christian, J. T. *Reliability and Statistics in Geotechnical Engineering*. Wiley, 2003.
* Melchers, R. E.; Beck, A. T. *Structural Reliability Analysis and Prediction*. 3ª ed. Wiley, 2018.
* Hasofer, A. M.; Lind, N. C. Exact and invariant second-moment code format. *J. Eng. Mech. Div. ASCE*, 100(1), 111-121, 1974.
* Rackwitz, R.; Fiessler, B. Structural reliability under combined random load sequences. *Computers & Structures*, 9(5), 489-494, 1978.
* Zhang, Y.; Der Kiureghian, A. Two improved algorithms for reliability analysis. *Reliability and Optimization of Structural Systems*, IFIP WG 7.5, 1995.
* Liu, P.-L.; Der Kiureghian, A. Multivariate distribution models with prescribed marginals and covariances. *Probabilistic Engineering Mechanics*, 1(2), 105-112, 1986.
* Rosenblueth, E. Point estimates for probability moments. *PNAS*, 72(10), 3812-3814, 1975.
* Cornell, C. A. Bounds on the reliability of structural systems. *J. Struct. Div. ASCE*, 93(1), 171-200, 1967.
* Ditlevsen, O. Narrow reliability bounds for structural systems. *J. Struct. Mech.*, 7(4), 453-472, 1979.
* Clopper, C. J.; Pearson, E. S. The use of confidence or fiducial limits illustrated in the case of the binomial. *Biometrika*, 26(4), 404-413, 1934.
* Barros, R. et al. Determinação do índice de confiabilidade e da probabilidade de ruína de fundações em estacas: estudo de caso. *XXXIV Jornadas Sul-Americanas de Engenharia Estrutural*, San Juan, 2010.
* Batista, S. H.; Rubatino, F. S.; Duarte, L. N. Probabilidade de ruína: aplicação dos métodos de Aoki e Monte Carlo. *XX COBRAMSEG*, Campinas, 2022. doi.org/10.4322/cobramseg.2022.0328.
* Curso *Probability Analysis in Civil Engineering*, Universidade Tongji (icourse163).
