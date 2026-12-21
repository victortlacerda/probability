# Mapa do curso e lista de exemplos de validação

Curso: *Probability Analysis in Civil Engineering*, Universidade de Tongji (icourse163), Dr. Jie Zhang. Material local: 42 PDFs de slides, 42 vídeos (cerca de 600 MB), lista de exercícios, testes dos capítulos 1 a 3 e prova (problemas 1 e 2) resolvidos.

## Conteúdo por capítulo e onde entra no roteiro

| Capítulo | Seções | Exemplos resolvidos (com número) | Fases |
| --- | --- | --- | --- |
| 1. Probabilidade básica | 1.1 conjuntos, 1.2 regras, 1.3 condicional, 1.4 probabilidade total | Estradas e rios (união/interseção), tubulações (De Morgan), lista de exercícios | 1 (sistemas) |
| 2. Variáveis aleatórias I | 2.1 a 2.6: discretas, contínuas, normal, lognormal, correlação, normal multivariada | cu normal e lognormal, muro de arrimo, c–φ bivariada condicional | 1, 2 |
| 3. Variáveis aleatórias II | 3.1 Bernoulli e período de retorno, 3.2 valor de projeto, 3.3 Poisson | Vento de 100 e 200 anos, V₁₀₀ e V₁₀₀₀, dano por sismo | 1, 2 |
| 4. FOSM e PEM | 4.1 funções lineares, 4.2 Taylor, 4.3 Rosenblueth | Pilar D+L+W, x₁ − 4x₂, x₁x₂ + x₁², **sapata (c, φ correlacionados)** | 1, 5 |
| 5. FORM | 5.1 limitações do FOSM, 5.2 geometria de β, 5.3 espaço u, 5.4 espaço n | R − S × ln R − ln S × R/S − 1, exp(x₁+6) − x₂, **sapata lognormal**, **estaca ponta + fuste** | 1, 5 |
| 6. Superfície de resposta | 6.1 regressão, 6.2 RSM, 6.3 RSM iterativa | x₁x₂ − x₃, **sapata iterativa** | 10 |
| 7. Monte Carlo | 7.1 a 7.5: amostras, vetores, integração, pf, importância | Fissura exponencial, coesão beta, **sapata c–φ correlacionados** | 1, 4 |
| 8. LRFD I | 8.1 incerteza do FS, 8.2 β × FS, 8.3 calibração, 8.4 Xangai | COVQ, COVFS, β = 4,22, φR = 0,518, **revisão do código de estacas de Xangai** | 3, 8 |
| 9. LRFD II | Vários fatores parciais pelo ponto de projeto | **Estaca ponta + fuste, β = 3** | 5, 8 |
| 10. Bayes I | 10.1 discreto, 10.2 preditiva, 10.3 contínuo | Acidentes (Poisson), estacas curtas, falhas em soldas | 9 |
| 11. Bayes II | 11.1 conjugada normal, 11.2 multivariada, 11.3 estacas com provas de carga | Coesão, fogo, c–φ bivariada, **viés do método com 3 provas de carga** | 9 |
| 12. Bayes III | 12.1 máxima densidade a posteriori, 12.2 identificação linear, 12.3 não linear | Coesão, viga, **talude rompido com superfície de resposta** | 9, 10 |

Em negrito: exemplos geotécnicos, os mais úteis como teste.

## Exemplos de validação: resumo

25 casos em `testes/casos_validacao.yaml` (mais os exemplos de capítulos 1 a 3 listados só no caderno), com detalhes no caderno de equações.

| Status | Quantidade | Casos |
| --- | --- | --- |
| ✅ Reproduzido | 12 | pilar, linear correlacionado, exp(x₁+6) − x₂, x₁x₂ − x₃, sapata Monte Carlo e importância, prova P1 e P2, COVFS e φR, fatores parciais do cap. 9, conjugadas (coesão, fogo, bivariada) |
| ⚠️ Corrigido (erro no slide) | 6 | 4.2 polinômio (derivada errada), 4.3 PEM (qu errado num ponto), 5.4 sapata (Solver parou antes do mínimo), 5.4 estaca (λ = ln μ), 6.3 RSM (geometria trocada), 11.3 (média dos logaritmos errada) |
| 🔶 Aproximado | 7 | 4.2 sapata (passo da diferença finita), 5.1 invariância, 8.4 Xangai, 12.3 viga, Barros et al. (duas soluções) e Batista et al. |

## Erros encontrados nos slides

1. **4.2, polinômio**: ∂g/∂x₁ = x₂ + 2x₁ vale 4 na média, não 3. β correto 0,866 (o slide dá 1,134).
2. **4.3, PEM da sapata**: qu(6 kPa; 27°) = 499,41 kPa, não 517,20. β correto 1,211 (slide 1,232).
3. **5.3**: o enunciado diz ρ = 0,5, mas a matriz usa −0,5 (o resultado 2,69 é para −0,5).
4. **5.4, sapata**: o Solver parou num ponto do estado-limite que não é o mais próximo (β = 2,83). O mínimo é 2,67. Enunciado e planilha também têm dados diferentes.
5. **5.4, estaca**: a planilha usa λ = ln μ para a lognormal, sem o termo −ζ²/2. β correto 2,714 (slide 2,858).
6. **6.3**: os qu da planilha correspondem a B = 1,5 m, Df = 0 e γ = 17 kN/m³, não aos dados do enunciado. β correto ≈ 3,53 (slide 4,40).
7. **11.1**: o enunciado lista 17 kPa no segundo ensaio, a conta usa 18 kPa.
8. **11.3**: média de ln(1,1), ln(0,9) e ln(1,05) é 0,0129, não 0,031. φR posterior 0,501 (slide 0,507).

Esses erros são material bom para a Fase 5 (comparador) e para posts: mostram por que a biblioteca precisa de testes automáticos.

## Correções ao roteiro

- **Exemplo 8.4**: γR = 1,6 é o fator do código antigo de Xangai. Os calibrados para β = 3,7 vão de 1,53 (cravada com prova de carga) a 2,29 (escavada por tabela). A validação da Fase 8 deve usar esses valores.
- **Sistemas (Fase 1)**: o capítulo 1 só tem álgebra de eventos; os limites vêm da literatura.
- **MCMC (Fase 9)**: os capítulos 11 e 12 não tratam de cadeias de Markov; usam conjugadas e máxima densidade a posteriori.
- **Nataf, HL-RF, fatores α, escala de flutuação, testes KS e AD, dados censurados, planejamento composto central**: não estão no curso (lista completa na seção 17 do caderno).
- **Rubatino et al. (2020)**: o artigo saiu nos anais do XX COBRAMSEG (Campinas, 2022), com Batista como primeiro autor. Citar como Batista, Rubatino e Duarte (2022).

## O que falta extrair dos vídeos

O texto e as equações vieram dos PDFs. Os vídeos não foram processados pelo agente-videoaula nesta fase. Pendências em que o vídeo pode esclarecer:

| Vídeo | Pergunta |
| --- | --- |
| 8.4 | Estatística de cargas e hipóteses usadas para os β do código antigo e do γR sugerido (não reproduzidos) |
| 12.3 | Resultado numérico da viga e do talude rompido (retroanálise) |
| 6.3 | Se o professor comenta a geometria da sapata |
| 5.4 | Se há correção oral da planilha lognormal |

Recomendação: rodar o agente-videoaula primeiro em 4.2, 4.3, 5.3, 5.4, 7.4, 7.5, 8.3, 8.4 e 11.3, que cobrem os exemplos das fases 1, 3 e 8.
