# Caderno de equações — Probability Analysis in Civil Engineering

Base teórica da biblioteca `nucleo` (Fase 1) e dos apps de confiabilidade. Uma seção por método, sempre com: equação, hipóteses, exemplo numérico do curso e valor conferido em Python (`docs/fase0/verificacao_referencia.py`).

Fonte: slides do curso *Probability Analysis in Civil Engineering* (Universidade de Tongji, icourse163, Dr. Jie Zhang), capítulos 1 a 12, mais os exercícios e a prova resolvidos.

Legenda do status de cada exemplo:

- ✅ **reproduzido**: o valor do slide foi obtido de forma independente.
- ⚠️ **corrigido**: o slide tem erro de conta, de digitação ou de planilha. O valor correto está indicado e é ele que entra nos testes.
- 🔶 **aproximado**: reproduzido dentro de 1% a 3%. A diferença vem de arredondamento ou de hipótese não declarada no slide.

---

## 0. Convenções usadas em todo o projeto

| Símbolo | Termo | Definição |
| --- | --- | --- |
| g(x) | Função de desempenho (margem de segurança) | g = resistência − solicitação; falha quando g < 0 |
| β | Índice de confiabilidade | pf = Φ(−β) = 1 − Φ(β) |
| pf | Probabilidade de falha | P[g(x) < 0] |
| μ, σ | Média e desvio padrão | |
| δ ou CV | Coeficiente de variação | σ/μ |
| ρ | Coeficiente de correlação | Também usado no capítulo 8 para a razão de cargas μQL/μQD (atenção ao contexto) |
| λ, ζ | Parâmetros da lognormal | Média e desvio padrão de ln x |
| λx (cap. 8 e 9) | Fator de viés | λx = μx / xn (média / valor nominal) |
| γ | Fator parcial | Ver as duas convenções na seção 11 |
| Φ, Φ⁻¹ | Função de distribuição acumulada da normal padrão e sua inversa | |

Duas convenções de fator de resistência aparecem no curso e precisam ficar explícitas no código:

- **Convenção chinesa (e brasileira, NBR 6122)**: Rn / γR = γD·QDn + γL·QLn, com γR > 1 (divisor).
- **Convenção internacional (LRFD americano)**: φR·Rn = γD·QDn + γL·QLn, com φR < 1 (multiplicador). O curso chama esse φR também de γR. Relação: γR(chinês) = 1 / φR(internacional).

---

## 1. Probabilidade básica (capítulo 1)

**Equações**

- União: P(E₁ ∪ E₂) = P(E₁) + P(E₂) − P(E₁E₂)
- Eventos mutuamente exclusivos: P(E₁E₂) = 0
- Eventos estatisticamente independentes: P(E₁E₂) = P(E₁)·P(E₂)
- Regra de De Morgan: complemento de (E₁ ∪ E₂) = (complemento de E₁)(complemento de E₂)
- Probabilidade condicional: P(A|B) = P(AB) / P(B)
- Teorema da probabilidade total: P(A) = Σ P(A|Eᵢ)·P(Eᵢ), com Eᵢ mutuamente exclusivos e coletivamente exaustivos
- Teorema de Bayes (discreto): P(Eᵢ|A) = P(A|Eᵢ)·P(Eᵢ) / P(A)

**Sistemas.** O curso trata sistemas só pela álgebra de eventos (exemplo das estradas: interrupção = E₃ ∪ E₁E₂). Para a biblioteca:

- Sistema em série (qualquer modo derruba): pf,sis = P(∪ Fᵢ). Limites simples (Cornell): max pfᵢ ≤ pf,sis ≤ 1 − Π(1 − pfᵢ).
- Sistema em paralelo (todos precisam falhar): pf,sis = P(∩ Fᵢ). Limites simples: Π pfᵢ ≤ pf,sis ≤ min pfᵢ.
- Limites estreitos de Ditlevsen (1979) para série, com as probabilidades conjuntas P(FᵢFⱼ): vêm da literatura, não do curso.

**Exemplos de validação** (lista de exercícios resolvida)

| Caso | Resultado | Status |
| --- | --- | --- |
| Cheia e sismo independentes, P = 0,1 cada: P(F ∪ E) | 0,19 | ✅ |
| Cheia e seca mutuamente exclusivas, P = 0,1 cada | 0,20 | ✅ |
| Táxi 0,1 / ônibus 0,9, atraso 0,01 / 0,1: P(atraso) | 0,091 | ✅ |
| P(A) = 0,1, P(B) = 0,3, P(A\|B) = 0,2: P(B\|A) | 0,60 | ✅ |

---

## 2. Variáveis aleatórias e distribuições (capítulo 2)

**Normal** N(μ, σ): P(x ≤ a) = Φ[(a − μ)/σ].

**Lognormal**: se ln x ~ N(λ, ζ),

```latex
\zeta^2 = \ln\left(1 + \delta^2\right) \qquad \lambda = \ln\mu - \tfrac{1}{2}\zeta^2 \qquad P(x < a) = \Phi\!\left(\frac{\ln a - \lambda}{\zeta}\right)
```

Para δ ≤ 0,3, ζ ≈ δ. Atenção: λ é ln da **mediana**, não da média. Esquecer o termo −ζ²/2 é o erro encontrado nas planilhas do capítulo 5 (ver seção 8).

**Correlação e normal bivariada.** Distribuição condicional de x₂ dado x₁ = a:

```latex
\mu_{2|1} = \mu_2 + \rho\,\sigma_2\,\frac{a-\mu_1}{\sigma_1} \qquad \sigma_{2|1} = \sigma_2\sqrt{1-\rho^2}
```

**Normal multivariada** com média μ e matriz de covariância C: f(x) = (2π)^(−n/2)|C|^(−1/2) exp[−½(x−μ)ᵀC⁻¹(x−μ)], com Cᵢⱼ = ρᵢⱼσᵢσⱼ.

**Exemplos de validação**

| Caso | Resultado | Status |
| --- | --- | --- |
| cu ~ N(20; 8) kPa: P(cu < 15) | 26,6% | ✅ |
| cu lognormal, média 20 e desvio 8 kPa: P(cu < 15) | 0,29 (ζ = 0,39) | ✅ |
| X ~ N(200; 30): P(230 < X ≤ 260) | 0,136 | ✅ |
| Atrito no muro para 99% de confiabilidade, X ~ N(200; 30) | 270 | ✅ |
| c, φ normal bivariada (8; 2 kPa / 30°; 3° / ρ = −0,5), c = 10 kPa: P(φ < 30°) | μ = 28,5°, σ = 2,60°, P = 0,718 | ✅ |
| Lista: coesão 12; 14; 18; 15; 16,2; 17,6; 13 kPa — média e desvio | 15,11 e 2,28 kPa | ✅ |
| Mesma amostra, normal: P(c < 10 kPa) / lognormal: P(c < 10 kPa) | 0,0124 / 0,0037 | ✅ |

O último exemplo é o mesmo argumento da Fase 3: com a mesma média e o mesmo desvio, a cauda inferior da lognormal é muito mais curta.

---

## 3. Período de retorno, sequência de Bernoulli e processo de Poisson (capítulo 3)

**Equações**

- Probabilidade anual de excedência p = 1/T.
- Binomial: P(x excedências em n anos) = C(n, x)·pˣ(1 − p)ⁿ⁻ˣ; nenhuma excedência: (1 − p)ⁿ.
- Valor de projeto para período T, com variável normal: x_T = μ + σ·Φ⁻¹(1 − 1/T).
- Poisson com taxa ν: P(x eventos em t) = (νt)ˣ e^(−νt)/x!; P(ao menos um) = 1 − e^(−νt).

**Exemplos de validação**

| Caso | Resultado | Status |
| --- | --- | --- |
| Vento de 100 anos, vida útil 100 anos: P(nenhuma excedência) | 0,366 | ✅ |
| Vento de 200 anos, vida útil 100 anos | 0,606 | ✅ |
| V ~ N(72; 8): V₁₀₀ / V₁₀₀₀ | 90,6 / 96,7 | ✅ |
| Projeto para 100 mph: período de retorno / P(excedência em 100 anos) | ≈ 4.300 anos / 0,023 | ✅ |
| Lista: dano por sismo (T = 100 anos, 0,99 em 50 anos) | d ≈ 2,0%; P(dano em 20 anos) ≈ 0,40% | ✅ |

---

## 4. Funções lineares de variáveis aleatórias (seção 4.1)

```latex
z = \sum a_i x_i \quad\Rightarrow\quad \mu_z = \sum a_i\mu_i \qquad \sigma_z^2 = \mathbf{A}\,\mathbf{C}\,\mathbf{A}^T
```

Se todas as xᵢ forem normais, z é normal (resultado exato).

**Exemplos de validação**

| Caso | Resultado | Status |
| --- | --- | --- |
| Pilar: S = D + L + W, D(4,2; 0,3), L(6,5; 0,8), W(3,4; 0,7): P(S > 18) | 0,000193 a 0,000207 (arredondamento de β = 3,55) | ✅ |
| Mesmo pilar, μR = 1,5 μS, CV da resistência 0,15: pf | 0,018 | ✅ |
| z = x₁ − 4x₂, x₁(10; 2), x₂(2; 2), ρ = −0,5: σz / P(z < 0) | 9,17 / 0,41 | ✅ |

---

## 5. Método de confiabilidade de primeira ordem pela média (FOSM, seção 4.2)

Expansão de Taylor de primeira ordem em torno da média:

```latex
\mu_g \approx g(\boldsymbol\mu) \qquad \sigma_g^2 \approx \mathbf{G}\,\mathbf{C}\,\mathbf{G}^T,\quad \mathbf{G} = \left[\frac{\partial g}{\partial x_1},\dots,\frac{\partial g}{\partial x_n}\right]_{\boldsymbol\mu} \qquad \beta = \frac{\mu_g}{\sigma_g}
```

Hipóteses: g normal; falha g < 0. Funciona bem quando g é quase linear e as dispersões são pequenas. Derivadas por diferenças finitas quando g é complicada.

**Atenção para a biblioteca:** o passo da diferença finita muda o resultado. O exemplo da sapata do curso usa diferença progressiva com passo Δ = 1 (1 kPa e 1°); com derivada exata, β muda de 0,964 para 1,041. A função `fosm` deve aceitar o passo e usar diferença central pequena por padrão.

**Exemplos de validação**

| Caso | Slide | Valor conferido | Status |
| --- | --- | --- | --- |
| z = x₁x₂ + x₁², x₁(1; 1), x₂(2; 2), ρ = −0,5 | μz = 3, σz = 2,646, β = 1,134 (z < 0) | σz = 3,464, β = 0,866 (z < 0); β = 0,577 (z < 1) | ⚠️ O slide calcula ∂g/∂x₁ = μ₂ + 2μ₁ como 3, mas vale 2 + 2 = 4. O enunciado também diz σ₁ = 2, mas a matriz usa σ₁ = 1. |
| Sapata (seção 6.1 abaixo), c(8; 2) kPa, φ(30°; 3°), ρ = −0,4, q = 500 kPa | μFS = 1,573, σFS = 0,595, β = 0,964, pf = 0,167 | Com Δ = 1 progressivo: 1,573 / 0,595 / 0,964. Com derivada exata: 1,574 / 0,551 / 1,041 / 0,149 | 🔶 Testar os dois |
| Prova, problema 1: G = YZ − M, Y(40; 5), Z(50; 2,5), M(1600; 200) | μG = 400, σG = 335,4, β = 1,193, pf = 0,117 | Idem | ✅ |

---

## 6. Método das estimativas pontuais de Rosenblueth (PEM, seção 4.3)

Avalia g nos 2ⁿ pontos μᵢ ± σᵢ, com pesos

```latex
P_{(s_1 s_2 \dots s_n)} = \frac{1}{2^n}\left[1 + \sum_{i=1}^{n-1}\sum_{j=i+1}^{n} s_i s_j \rho_{ij}\right] \qquad E[y^m] \approx \sum P_i\,y_i^m
```

sᵢ = +1 ou −1. Com duas variáveis: P₊₊ = P₋₋ = (1 + ρ)/4 e P₊₋ = P₋₊ = (1 − ρ)/4. Mais adequado para variáveis simétricas. É uma quadratura de Gauss-Hermite (Christian e Baecher, 1999).

**Modelo da sapata usado nos capítulos 4 a 7** (capacidade de carga com fatores de Brinch Hansen):

```latex
q_u = 0{,}5\,\gamma B N_\gamma + c N_c + \gamma D_f N_q \quad N_q = \tan^2\!\left(\tfrac{\pi}{4}+\tfrac{\phi}{2}\right)e^{\pi\tan\phi} \quad N_c = (N_q-1)\cot\phi \quad N_\gamma = 1{,}8\,(N_q-1)\tan\phi
```

**Exemplo de validação** (B = 2 m, Df = 0,5 m, γ = 20 kN/m³, q = 500 kPa, c(8; 2), φ(30°; 3°), ρ = −0,4)

| Ponto (c; φ) | Peso | qu do slide | qu conferido |
| --- | --- | --- | --- |
| 10; 33 | 0,15 | 1233,92 | 1233,92 |
| 10; 27 | 0,35 | 595,18 | 595,18 |
| 6; 33 | 0,35 | 1079,37 | 1079,37 |
| 6; 27 | 0,15 | **517,20** | **499,41** |

Resultado: slide μFS = 1,697, σFS = 0,566, β = 1,232, pf = 0,109; conferido μFS = 1,692, σFS = 0,572, β = 1,211, pf = 0,113. ⚠️ O slide errou o qu do ponto (6; 27). O teste deve usar 1,211.

---

## 7. Limitações do método de primeira ordem pela média (seção 5.1)

R(500; 150) kN e S(350; 87,5) kN:

| Função | Distribuição | β (FOSM) slide | β conferido | Status |
| --- | --- | --- | --- | --- |
| g = R − S | normal | 0,86 | 0,864 (exato) | ✅ |
| g = ln R − ln S | lognormal | 0,93 | 0,913 (FOSM); 0,898 (exato) | 🔶 slide arredonda μg = 0,35 e σg = 0,38 |
| g = R/S − 1 | lognormal | 0,77 | 0,768 | ✅ |

Mesma falha, três valores de β: o FOSM depende da forma de escrever g e ignora a distribuição. Este é o caso da demonstração da Fase 5 (o FORM dá o mesmo β nas três formas).

---

## 8. Método avançado de confiabilidade de primeira ordem (AFORM ou FORM, seções 5.2 a 5.4)

**Formulação geométrica.** β é a distância da origem ao estado-limite no espaço normal padrão não correlacionado (espaço u). O ponto mais próximo é o ponto de projeto (MPP, ponto mais provável de falha).

```latex
\beta = \min_{g(\mathbf{x})=0}\sqrt{\mathbf{u}^T\mathbf{u}} = \min_{g(\mathbf{x})=0}\sqrt{\mathbf{n}^T\mathbf{R}^{-1}\mathbf{n}} \qquad p_f \approx \Phi(-\beta)
```

- n: variáveis reduzidas correlacionadas; R: matriz de correlação; u = L⁻¹n, com R = LLᵀ (decomposição de Cholesky).
- Normal: x = μ + nσ. Lognormal: x = exp(λ + nζ). Outras distribuições: transformação de Rosenblatt ou Nataf (Low e Tang, 2007).
- O curso resolve a minimização com o Solver do Excel (método de Low e Tang). Na biblioteca, usar o algoritmo de Hasofer-Lind-Rackwitz-Fiessler (HL-RF), com o otimizador restrito como verificação:

```latex
\mathbf{u}_{k+1} = \frac{\nabla g(\mathbf{u}_k)^T\mathbf{u}_k - g(\mathbf{u}_k)}{\lVert\nabla g(\mathbf{u}_k)\rVert^2}\,\nabla g(\mathbf{u}_k) \qquad \boldsymbol\alpha = -\frac{\nabla g(\mathbf{u}^*)}{\lVert\nabla g(\mathbf{u}^*)\rVert} \qquad \beta = \boldsymbol\alpha^T\mathbf{u}^*
```

- Fatores de sensibilidade: αᵢ² (soma 1) é a fração da incerteza vinda de cada variável. Não estão nos slides; vêm da literatura.
- Limitação: continua sendo linearização, agora no ponto de projeto. Não capta curvatura do estado-limite.

**Exemplos de validação**

| Caso | Slide | Conferido | Status |
| --- | --- | --- | --- |
| y = exp(x₁ + 6) − x₂, x₁(1; 2), x₂(2; 2) normais, ρ = −0,5 | β = 2,69; x* = (−4,32; 5,34) | β = 2,691; x* = (−4,324; 5,345) | ✅ O enunciado diz ρ = 0,5, mas a matriz usa −0,5. Com +0,5, β = 3,641. |
| Sapata, Df = 0, γ = 17 kN/m³, B = 1,5 m; c, φ, q lognormais | β = 2,8287, pf = 0,23%, x* = (12,04; 18,38; 195,44) | β = 2,67 a 2,68; x* ≈ (11,1; 17,6; 171,7) | ⚠️ O ponto do slide está sobre o estado-limite, mas não é o mais próximo: o Solver parou antes do mínimo. Além disso, o enunciado (c 15 ± 5; q 200 ± 30) não bate com a planilha (c 15 ± 3; q 120 ± 24). Usar a planilha: β = 2,672 com λ correto. |
| Estaca: g = RS + RT − QL − QD, QL(100; 20), QD(300; 30), RS(600; 180), RT(200; 60) kN, todas lognormais | β = 2,858, pf = 0,21% | β = 2,714 | ⚠️ A planilha usa λ = ln μ (sem −ζ²/2). Com esse erro, β = 2,858 é reproduzido exatamente. O correto é 2,714. |

---

## 9. Método da superfície de resposta (RSM, capítulo 6)

**Regressão.** Para y ≈ b₀ + Σ bᵢxᵢ + Σ bₖ₊ᵢxᵢ² (quadrática sem termos cruzados), XB = Y; com mais pontos que coeficientes, mínimos quadrados B = (XᵀX)⁻¹XᵀY.

**Pontos de calibração:** 2n + 1 pontos, {μ} e {μᵢ ± mσᵢ}, com m entre 1 e 3.

**Superfície iterativa (Bucher e Bourgund):**

1. Ajustar a superfície em torno da média.
2. Achar o ponto de projeto x_D com o FORM sobre a superfície.
3. Novo centro: x_c = μ + (x_D − μ)·g(μ)/[g(μ) − g(x_D)], ou simplesmente x_c = x_D.
4. Repetir até β estabilizar.

**Exemplos de validação**

| Caso | Slide | Conferido | Status |
| --- | --- | --- | --- |
| g = x₁x₂ − x₃, x₁(10; 2), x₂(3; 2), x₃(25; 6) normais independentes, m = 1 | β(RSM) = 0,2301; β(FORM exato) = 0,2325, x* = (9,888; 2,568; 25,393) | FORM exato 0,2325, mesmo x* | ✅ |
| Sapata iterativa, c(8; 2), φ(30°; 3°) normais independentes, q = 120 kPa | β = 4,5258 → 4,4031 → 4,4031 | β = 3,53 (FORM direto e superfície iterativa convergem para 3,529) | ⚠️ O enunciado diz B = 2 m, Df = 0,5 m e γ = 20, mas os valores de qu da planilha só batem com B = 1,5 m, Df = 0 e γ = 17 (geometria do exemplo 5.4). Mesmo com essa geometria, os β e os pontos do slide são inconsistentes entre si. Usar 3,53. |

Exemplo do capítulo 12.3 que interessa à Fase 10: superfície de resposta do fator de segurança de um talude real, FS = 5,767·10⁻² + 8,816·10⁻³c₁ + 5,132·10⁻³φ₁ + 3,561·10⁻²φ₂ − 6,698·10⁻⁶c₁² + 1,148·10⁻⁴φ₁² + 3,793·10⁻⁴φ₂², com c₁ ~ N(14,4; 2,88) kPa, φ₁ ~ N(35°; 5,25°), φ₂ ~ N(25°; 3,75°).

---

## 10. Simulação de Monte Carlo (capítulo 7)

**Geração de amostras**

- Transformada inversa: x = F⁻¹(u), u ~ U(0, 1). Exemplo: exponencial, x = −ln(1 − u)/λ.
- Aceitação e rejeição: amostra x* de s(x); aceita se u < f(x*)/[c·s(x*)], com c ≥ max f/s. Exemplo do curso: coesão beta em [10; 20] kPa, q = 6, r = 2, c = 3.
- Vetor normal correlacionado: x = μ + V·Λ^(1/2)·z (autovalores e autovetores de C). Equivalente: x = μ + L·z, com C = LLᵀ (Cholesky). Na biblioteca, usar Cholesky e a transformação de Nataf para marginais não normais (Nataf não está no curso).

**Integração e probabilidade de falha**

```latex
\hat p_f = \frac{1}{N}\sum_{i=1}^{N} I(\mathbf{x}_i) \qquad \mathrm{COV}(\hat p_f) \approx \sqrt{\frac{1-\hat p_f}{N\,\hat p_f}} \qquad N = \frac{1-\hat p_f}{\hat p_f\,\mathrm{COV}^2}
```

Para COV de 10%: pf = 10⁻² exige cerca de 10⁴ simulações; pf = 10⁻⁴, cerca de 10⁶.

**Amostragem por importância.** Amostra de s(x) centrada no ponto de projeto do FORM, com a mesma covariância (Harbitz, 1986):

```latex
\hat p_f = \frac{1}{N}\sum I(\mathbf{x}_i)\,w(\mathbf{x}_i) \qquad w = \frac{f(\mathbf{x})}{s(\mathbf{x})} \qquad \mathrm{var}(\hat p_f) \approx \frac{1}{N}\left[\frac{1}{N}\sum (I w)^2 - \hat p_f^2\right]
```

**Exemplos de validação**

| Caso | Slide | Conferido | Status |
| --- | --- | --- | --- |
| g = x₁x₂ − x₃ (dados da seção 9) | N = 1000: pf = 0,438 (COV 3,6%) | pf = 0,425 (N = 2·10⁶) | ✅ dentro do erro amostral |
| Sapata B = 2 m, Df = 0,5 m, γ = 20, q = 500; c ~ N(20; 5), φ ~ N(30°; 6°), ρ = −0,5 | Monte Carlo N = 1000: 5,70% (COV 12,9%). FORM: β = 1,5634, pf = 5,9%, x* = (21,74; 21,04). Importância N = 1000: 5,94% (COV 4,35%) | Monte Carlo N = 2·10⁶: 5,94%. FORM: β = 1,5634, x* = (21,74; 21,04) | ✅ |
| Prova, problema 1 por Monte Carlo (N = 200) | pf = 24/200 = 0,12, COV 19%; para COV 5%: N ≈ 2.933 | pf = 0,116 (N = 2·10⁶); FORM β = 1,204 | ✅ |

---

## 11. Incerteza do fator de segurança e projeto por fatores de carga e resistência (LRFD, capítulo 8)

**Incerteza das cargas e do fator de segurança (FS)**, com ρ = μQL/μQD (razão de cargas) e cargas independentes:

```latex
\mathrm{COV}_Q = \frac{\sqrt{\mathrm{COV}_{QD}^2 + \rho^2\,\mathrm{COV}_{QL}^2}}{1+\rho} \qquad \mathrm{COV}_{FS} \approx \sqrt{\mathrm{COV}_R^2 + \mathrm{COV}_Q^2}
```

**β em função do fator de segurança médio** (FS lognormal):

```latex
\beta = \frac{\ln\!\left(\mu_{FS}\big/\sqrt{1+\mathrm{COV}_{FS}^2}\right)}{\sqrt{\ln(1+\mathrm{COV}_{FS}^2)}} \qquad \mu_{FS} = \sqrt{1+\mathrm{COV}_{FS}^2}\;\exp\!\left[\beta\sqrt{\ln(1+\mathrm{COV}_{FS}^2)}\right]
```

**FS nominal × FS médio**, com fatores de viés λ:

```latex
FS_n = \frac{R_n}{Q_{Dn}+Q_{Ln}} \qquad \mu_{FS} = \frac{\lambda_R\,(1/\lambda_{QD} + \rho/\lambda_{QL})}{1+\rho}\,FS_n
```

**Calibração do fator de resistência** (convenção internacional, φR multiplicador):

```latex
\phi_R = \frac{\lambda_R}{1+\rho}\left(\frac{\gamma_{QD}}{\lambda_{QD}} + \frac{\rho\,\gamma_{QL}}{\lambda_{QL}}\right)\frac{1}{\sqrt{1+\mathrm{COV}_{FS}^2}\,\exp\!\left[\beta\sqrt{\ln(1+\mathrm{COV}_{FS}^2)}\right]}
```

Na convenção chinesa e brasileira, γR = 1/φR.

**Exemplos de validação**

| Caso | Slide | Conferido | Status |
| --- | --- | --- | --- |
| ρ = 0,2, COVQD = 0,07, COVQL = 0,29: COVQ | 0,076 | 0,0758 | ✅ |
| COVR = 0,2: COVFS / β para μFS = 2,5 | 0,214 / 4,22 | 0,2139 / 4,227 | ✅ |
| Fator multiplicativo para β = 3,0 (λ = 1, γ = 1) | 0,518 | 0,519 | ✅ |
| Prova, problema 2: λR = 1,3, COVR = 0,30, λQ = 1,1, COVQ = 0,15, uma carga só | β = 1,96 para μFS = 2,0; φR = 0,505 para β = 3 (γQ = 1,2) | 1,96 / 0,505 | ✅ |

**Exemplo 8.4: revisão do código de estacas de Xangai.** Este é o modelo da Fase 8 e precisa de uma correção no roteiro: **γR = 1,6 não é o valor calibrado**, é o fator do código antigo de Xangai (2000), que usava γQD = 1,2 e γQL = 1,4 e implicava FS nominal ≈ 2,0. A calibração com dados locais (146 estacas cravadas de 32 obras e 37 escavadas de 10 obras) produziu fatores diferentes por tipo de estaca e método.

Incertezas calibradas da resistência (N = N₁·N₂, variabilidade dentro da obra × entre obras):

| | Cravada, prova de carga | Cravada, tabela de projeto | Cravada, ensaio de cone (CPT) | Escavada, prova de carga | Escavada, tabela de projeto |
| --- | --- | --- | --- | --- | --- |
| λR | 1,000 | 1,025 | 1,006 | 1,000 | 0,952 |
| COVR | 0,087 | 0,168 | 0,127 | 0,093 | 0,196 |
| γR calibrado, β alvo 3,7, γQD = γQL = 1,0 | 1,53 | 1,93 | 1,72 | 1,56 | 2,29 |
| γR calibrado, β alvo 3,7, γQD = 1,2, γQL = 1,4 | 1,24 | 1,61 | 1,40 | 1,26 | 1,77 |
| γR sugerido (julgamento de engenharia) | 1,80 | 2,00 | 2,00 | 1,90 | 2,00 |
| β do código antigo, ρ = 0,2 (slide) | 6,00 | 3,89 | 4,71 | 5,77 | 3,06 |
| β com o γR sugerido (slide) | 5,09 | 3,75 | 4,67 | 5,34 | 3,29 |

Conferência: os γR calibrados são reproduzidos pelo FORM com QD, QL e R lognormais separados (β obtido = 3,68 a 3,70) ✅. A fórmula fechada com COVFS dá 1,54; 1,95; 1,73; 1,57; 2,32 (diferença de até 1,3%) 🔶. As duas últimas linhas (β do código antigo e do sugerido) **não foram reproduzidas**: o FORM dá 5,66; 3,81; 4,61; 5,50; 2,98 e 4,97; 3,88; 4,70; 5,22; 3,04. Diferença de 0,1 a 0,3 em β, provavelmente por estatística de carga não informada nos slides. Na Fase 8, validar pelos γR calibrados, não por 1,6.

Estatística de cargas adotada no estudo: λQD = λQL = 1,0, COVQD = 0,07, COVQL = 0,29 (código chinês de 2002).

---

## 12. Vários fatores parciais pelo ponto de projeto (capítulo 9)

Com o ponto de projeto x* do FORM, cada fator parcial é a razão entre o valor no ponto de projeto e o nominal:

```latex
\gamma_{x_i} = \frac{x_i^*}{x_{ni}} \qquad g(\gamma_{x_1}x_{n1},\dots,\gamma_{x_n}x_{nn}) = 0
```

Garante que o projeto com esses fatores atinge exatamente o β alvo. Os fatores mudam com a variabilidade do terreno, por isso um único conjunto de fatores geotécnicos para todo um código é difícil.

**Exemplo de validação** (estaca com resistências de ponta e de fuste separadas): g = RS + RT − QL − QD; RS ~ LN(600; 120), RT ~ LN(200; 60), ρ = 0,2, COVQD = 0,07, COVQL = 0,29, λQD = 1,08, λQL = 1,15, λRS = λRT = 1,0, β alvo 3,0.

| | QL | QD | RS | RT |
| --- | --- | --- | --- | --- |
| Slide | 1,4171 | 1,1499 | 0,61 | 0,659 |
| Conferido | 1,417 | 1,150 | 0,610 | 0,659 |

✅ (μQD = 379,8 kN e μQL = 75,96 kN são os valores que fecham β = 3,0.)

---

## 13. Atualização bayesiana: conceitos (capítulo 10)

```latex
f(\theta\mid D) = k\,L(\theta)\,f(\theta) \qquad k^{-1} = \int L(\theta)f(\theta)\,d\theta \qquad P(x<a\mid D) = \int P(x<a\mid\theta)\,f(\theta\mid D)\,d\theta
```

L(θ) = P(D|θ) é a verossimilhança. A última integral é a probabilidade preditiva (a incerteza de θ entra na previsão).

**Exemplos do curso** (bons para testes da integração numérica):

- Acidentes em cruzamento: Poisson com taxa ν, priori f(ν) = 0,274/ν em [0,5; 20], um acidente em 5 meses → posteriori 0,274·k·e^(−ν/12)/12 com k = 4,738.
- Estacas curtas: priori uniforme para p; 3 inspecionadas, 3 curtas → f(p|D) = 4p³.
- Detecção de falhas em soldas: priori triangular, nenhuma falha encontrada → k = 2,378. Este exemplo usa a probabilidade de **não** detectar, 1 − P(D|x). É o mesmo raciocínio dos dados censurados da Fase 9 (prova de carga que não rompeu).

---

## 14. Prioris conjugadas (capítulo 11)

Média μ de uma normal com σ conhecido, priori μ ~ N(μμ, σμ), n dados com média d:

```latex
\mu_{\mu|D} = \frac{\mu_\mu\,\sigma^2/n + d\,\sigma_\mu^2}{\sigma^2/n + \sigma_\mu^2} \qquad \sigma_{\mu|D} = \sqrt{\frac{\sigma_\mu^2\,\sigma^2/n}{\sigma^2/n + \sigma_\mu^2}} \qquad x\mid D \sim N\!\left(\mu_{\mu|D},\ \sqrt{\sigma_{\mu|D}^2+\sigma^2}\right)
```

Versão multivariada: C_μ|D = (C_μ⁻¹ + nC⁻¹)⁻¹, μ_μ|D = C_μ|D(C_μ⁻¹μμ + nC⁻¹d), C_x|D = C_μ|D + C.

Erro comum apontado no curso: essas fórmulas atualizam a **média** de uma variável, não a variável em si. Não servem para "combinar" dois ensaios de coesão.

**Exemplos de validação**

| Caso | Resultado | Status |
| --- | --- | --- |
| Coesão: σ = 4, priori N(20; 3), dados 15, 18 e 21 kPa | μμ\|D = 18,74, σμ\|D = 1,83, preditiva N(18,74; 4,4) | ✅ (o enunciado diz 17 no segundo dado, mas a conta usa 18) |
| Fogo: T ~ N(μ; 0,5) h, priori μ = 3 h com CV 20%, ensaios 2 e 3 h | μ\|D = 2,63 h, σ = 0,30 h, P(T < 1 h) = 0,25% | ✅ |
| (c, φ) bivariada: C = diag(16; 9), priori μ ~ MV({12; 28}, diag(9; 8)), 4 ensaios | μ\|D = (11,515; 31,863), C_μ\|D = diag(2,769; 1,756) | ✅ |

**Exemplo 11.3: estaca com provas de carga** (modelo da Fase 9). Viés do método x = Ra/Rc lognormal, y = ln x ~ N(μ; 0,2), priori μ ~ N(0; 0,15). ρ = 0,2, COVQD = 0,07, COVQL = 0,29, λQ = γQ = 1, β alvo 3,0.

| | Slide | Conferido | Status |
| --- | --- | --- | --- |
| Priori: μx, COVx, φR | 1,032; 0,254; 0,457 | 1,032; 0,254; 0,456 | ✅ |
| Média de ln(1,1), ln(0,9), ln(1,05) | 0,031 | **0,0129** | ⚠️ erro de conta no slide |
| Posteriori: μμ\|D, σμ\|D | 0,019; 0,091 | 0,008; 0,091 | ⚠️ |
| Posteriori: μx, COVx, φR | 1,044; 0,222; 0,507 | 1,033; 0,223; 0,501 | ⚠️ A conclusão do slide (o fator sobe de 0,457 para cerca de 0,50 com três provas) se mantém. |

Neste exemplo as três provas romperam (valores medidos). O caso censurado (prova que parou sem romper) não está no curso e é o diferencial da Fase 9.

---

## 15. Métodos de inferência a posteriori (capítulo 12)

**Máxima densidade a posteriori (MPD, aproximação de Laplace).** Com q(θ) = L(θ|D)·f(θ) não normalizada:

```latex
\boldsymbol\mu_{\theta|D} = \boldsymbol\theta^* = \arg\max q(\boldsymbol\theta) \qquad \mathbf{C}_{\theta|D} = \left[-\frac{\partial^2 \ln q(\boldsymbol\theta)}{\partial\boldsymbol\theta\,\partial\boldsymbol\theta^T}\right]^{-1}_{\boldsymbol\theta^*}
```

**Identificação de sistemas** (modelo d = g(θ) + erro, priori MV(μθ, Cθ), erro MV(0, CT)). Função de desajuste:

```latex
S(\boldsymbol\theta) = [g(\boldsymbol\theta)-\mathbf{d}]^T\mathbf{C}_T^{-1}[g(\boldsymbol\theta)-\mathbf{d}] + (\boldsymbol\theta-\boldsymbol\mu_\theta)^T\mathbf{C}_\theta^{-1}(\boldsymbol\theta-\boldsymbol\mu_\theta) \qquad \mathbf{C}_{\theta|d} = \left(\mathbf{G}^T\mathbf{C}_T^{-1}\mathbf{G} + \mathbf{C}_\theta^{-1}\right)^{-1}
```

Exato para modelo linear; aproximação linearizada no ponto θ* para modelo não linear (Tarantola, 2005).

**Exemplos de validação**

| Caso | Resultado | Status |
| --- | --- | --- |
| MPD da coesão (mesmos dados da seção 14) | 18,74 e 1,83 kPa (igual à conjugada) | ✅ |
| Viga: δ = FL³/(3EI), b = 0,05 m, h = 0,1 m, L = 4 m, F = 1000 N, E ~ N(100; 20) GPa, δ medido 25 mm ± 1 mm | E* ≈ 192 GPa, σ ≈ 6,8 GPa (o slide só mostra o gráfico, com pico entre 175 e 200 GPa) | 🔶 conferir no vídeo |
| Talude que rompeu (retroanálise, FS = 1 observado) com a superfície de resposta da seção 9 | Sem valor numérico extraído | Pendente: vídeo 12.3 |

**MCMC não está no curso.** O capítulo 12 usa máxima densidade a posteriori e identificação de sistemas, não cadeias de Markov. O algoritmo de Metropolis-Hastings da Fase 9 vem da literatura; o teste é a concordância com a solução conjugada.

---

## 16. Fórmulas brasileiras: fator de segurança probabilístico de Aoki

Resistência R e solicitação S com coeficientes de variação vR e vS, FS = μR/μS:

```latex
\beta_{normal} = \frac{1 - 1/FS}{\sqrt{v_R^2 + (v_S/FS)^2}} \qquad \beta_{lognormal} = \frac{\ln\!\left(FS\sqrt{\dfrac{1+v_S^2}{1+v_R^2}}\right)}{\sqrt{\ln\left[(1+v_R^2)(1+v_S^2)\right]}}
```

Inversa da normal (Barros et al., 2010): FS = [1 + β√(vS² + vR² − β²vS²vR²)] / (1 − β²vR²).

Decomposição: FS = (γS·γR)(γf·γm), com Sk = Sm + 1,645σS e Rk = Rm − 1,645σR.

**Exemplos de validação** (valores recalculados)

| Caso | FS | vR | vS | β normal (1/pf) | β lognormal (1/pf) |
| --- | --- | --- | --- | --- | --- |
| Barros et al. (2010), solução 1 | 2,08 | 0,117 | 0,081 | 4,21 (1 em 79 mil) | 5,14 (1 em 7,1 milhões) |
| Barros et al. (2010), solução 2 | 2,00 | 0,197 | 0,081 | 2,49 (1 em 155) | 3,21 (1 em 1.490) |
| Batista, Rubatino e Duarte (2022) | 3,37 | 0,215 | 0,117 | 3,23 (1 em 1.610) | 4,95 (1 em 2,6 milhões) |

🔶 Os artigos publicam 4,22; 2,48 e 3,24 (normal). A diferença na segunda casa decimal vem do arredondamento de FS, vR e vS. O roteiro tinha 1 em 7,7 milhões, 1 em 1.400 e 1 em 2,8 milhões para a lognormal; os valores acima são os recalculados. Tolerância dos testes: 0,02 em β.

---

## 17. O que o roteiro atribui ao curso mas vem da literatura

| Tema no roteiro | O que o curso tem | Fonte a usar |
| --- | --- | --- |
| Sistemas em série e paralelo com limites (Fase 1, passo 9) | Só álgebra de eventos (capítulo 1) | Ang e Tang (2007); Ditlevsen (1979) |
| Transformação de Nataf (Fase 1, passo 3) | Normal e lognormal; Cholesky e autovetores | Liu e Der Kiureghian (1986) |
| Algoritmo HL-RF (Fase 1, passo 8) | FORM com o Solver do Excel | Hasofer e Lind (1974); Rackwitz e Fiessler (1978) |
| Fatores de sensibilidade α | Não aparecem | Idem |
| Escala de flutuação e redução de variância (Fase 2) | Não aparecem | Vanmarcke (1977); Phoon e Kulhawy (1999) |
| Testes de aderência KS e AD (Fase 2) | Não aparecem (só histograma) | Literatura estatística |
| Dados censurados de provas de carga (Fase 9) | Só a ideia de "não detectar" (falhas em soldas, capítulo 10) | Literatura sobre provas de carga sem ruptura (levantar na Fase 9) |
| Cadeias de Markov, MCMC (Fase 9) | Máxima densidade a posteriori e identificação de sistemas (capítulo 12) | Literatura bayesiana |
| Planejamento composto central (Fase 10) | 2n + 1 pontos (capítulo 6) | Literatura de superfície de resposta |
| γR = 1,6 "calibrado" (Fase 8) | 1,6 é o fator antigo; os calibrados são 1,53 a 2,29 | Seção 11 acima |

---

## Referências citadas nos slides

- Christian, J. T.; Baecher, G. B. (1999). Point-estimate method as numerical quadrature. *Journal of Geotechnical and Geoenvironmental Engineering*, 125(9), 779-786.
- Harbitz, A. (1986). An efficient sampling method for probability of failure calculation. *Structural Safety*, 3(2), 109-115.
- Low, B. K.; Tang, W. H. (2007). Efficient spreadsheet algorithm for first-order reliability method. *Journal of Engineering Mechanics*, 133(12), 1378-1387.
- Tarantola, A. (2005). *Inverse problem theory and methods for model parameter estimation*. SIAM.
- Zhang, L. M.; Chu, L. F. (2009). Calibration of methods for designing large-diameter bored piles: ultimate limit state. *Soils and Foundations*, 49(6).
- Phoon, K. K.; Becker, D. E.; Kulhawy, F. H.; Honjo, Y.; Ovesen, N. K.; Lo, S. R. (2003). Why consider reliability analysis for geotechnical limit state design? LSD2003, Cambridge (citado no exemplo 8.4).
