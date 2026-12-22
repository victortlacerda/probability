# Comparador de métodos de confiabilidade (Fase 5)

O app resolve o mesmo problema por quatro métodos, mede o erro de cada um em relação à simulação e conta quantas vezes a função foi avaliada.

## Como abrir

Dois cliques em `instalar.bat` (uma vez) e depois em `PROGRAMA_COMPARADOR.bat`. No terminal: `python programa_comparador.py`.

## Problemas disponíveis

- **Exemplos do curso:** dez problemas dos capítulos 4, 5 e 9 e da prova, com o valor do slide ao lado do valor conferido.
- **Modelos da Fase 4:** sapata, estaca, tubulão, muro de arrimo e talude infinito. Um projeto salvo no app de cenários também abre aqui.
- **Fórmula própria:** margem de segurança (falha abaixo de 0) ou fator de segurança (FS, falha abaixo de 1).

## O que cada aba mostra

| Aba | Conteúdo | Passo do roteiro |
| --- | --- | --- |
| Comparação | Índice de confiabilidade (β), probabilidade de falha (pf), erro, avaliações e tempo estimado; origem do erro do FOSM | 2 e 3 |
| Ponto de projeto | Espaço normal padrão, superfície de falha e animação das iterações do algoritmo de Hasofer-Lind-Rackwitz-Fiessler (HL-RF), com GIF | 4 |
| Sensibilidade | Parcela da incerteza de cada variável, α² ou γ² | 5 |
| Invariância | A mesma falha escrita de três modos, com R e S e com o seu problema | 6 |
| Fatores parciais | Ponto de projeto dividido pelo valor nominal | 7 |
| Memória e exportação | Memória de cálculo no padrão da ABNT em PDF, Word e HTML; resultados em CSV; configuração em JSON | – |

## Decisões de cálculo

1. **Referência.** Monte Carlo com pelo menos 200 mil simulações, até o coeficiente de variação (CV) da pf chegar a 2%. Se isso pedir mais que 2 milhões, a referência é a amostragem por importância, conferida contra a contagem direta.
2. **Suficiente.** O método é suficiente se a diferença no índice de confiabilidade (β) for de até 0,10. É uma escolha do projeto, editável.
3. **Origem do erro do FOSM.** O FORM é repetido com variáveis normais de mesma média e mesmo desvio. A diferença total se separa em três parcelas: linearizar na média, ignorar a distribuição e curvatura da superfície de falha.
4. **Ponto de projeto errado.** O app procura falha a 97% da distância encontrada, em 20 mil direções. Se achar, refaz a busca a partir dali e avisa. Essas avaliações de conferência não entram no custo do FORM; as tentativas que não convergiram entram.
5. **Mais de duas variáveis.** A figura é um corte que passa pelo ponto de projeto. Os pontos das iterações são projeções.
6. **Variáveis correlacionadas.** α² depende da ordem das variáveis. O gráfico usa o vetor γ de Der Kiureghian (2005).
7. **Ângulo de atrito.** O fator parcial é aplicado à tangente.
8. **Conjunto de verificações do muro.** O FORM só enxerga o modo mais próximo. A amostragem por importância usa um centro por modo.

## Validação

| Exemplo | Método | Slide | Conferido na Fase 0 | App |
| --- | --- | --- | --- | --- |
| 4.2 Polinômio | FOSM | 1,134 | 0,866 | 0,866 |
| 4.2 Sapata | FOSM | 0,964 | 1,041 | 1,041 |
| 4.3 Sapata | PEM | 1,232 | 1,211 | 1,211 |
| 5.1 R - S; R/S - 1; ln R - ln S | FOSM | 0,86; 0,77; 0,93 | 0,864; 0,768; 0,913 | 0,864; 0,768; 0,913 |
| 5.1 As três formas | FORM | – | 0,898 | 0,898 |
| 5.3 Exponencial | FORM | 2,69 | 2,691 | 2,691 |
| 5.4 Sapata | FORM | 2,829 | 2,672 | 2,672 |
| 5.4 Estaca | FORM | 2,858 | 2,714 | 2,714 |
| 9 Fatores (QL; QD; RS; RT) | FORM | 1,417; 1,150; 0,61; 0,659 | 1,417; 1,150; 0,610; 0,659 | 1,417; 1,150; 0,610; 0,659 |

Onde o slide difere, o erro está nele e foi reproduzido no [caderno](../../cadernos/capitulos_4_e_5.ipynb), com exceção do 5.4 Sapata, em que o Solver parou antes do mínimo. Cada ponto de projeto também foi conferido com um otimizador independente. Os testes estão em `testes/test_fase5_comparador.py`.

## Limitações

Dúvidas a confirmar: [pendências](../pendencias.md).

- A conclusão sobre qual método basta vale para o problema calculado, e não em geral.
- O FORM troca a superfície de falha por um plano. Com superfície muito curva ou com dois ramos, ele erra, como no polinômio da seção 4.2.
- A procura por um ponto mais próximo é por amostragem e pode falhar com muitas variáveis.
- Os fatores parciais são de um projeto só. Fatores de norma exigem a calibração da Fase 8.

## Referências

- Der Kiureghian, A. (2005). First- and second-order reliability methods. *Engineering Design Reliability Handbook*, CRC, cap. 14.
- Hasofer, A. M.; Lind, N. C. (1974). Exact and invariant second-moment code format. *J. Eng. Mech. Div.*, 100(1), 111-121.
- Rackwitz, R.; Fiessler, B. (1978). Structural reliability under combined random load sequences. *Computers & Structures*, 9(5), 489-494.
- Rosenblueth, E. (1975). Point estimates for probability moments. *PNAS*, 72(10), 3812-3814.
- Zhang, J. *Probability Analysis in Civil Engineering*. Universidade de Tongji, icourse163.
