# App de Monte Carlo de cenários do fator de segurança (Fase 4)

O app sorteia milhares de combinações dos parâmetros do solo e das cargas, calcula o fator de segurança (FS) de cada uma e compara cenários de projeto pela probabilidade de falha (pf) e pelo índice de confiabilidade (β).

## Como abrir

Dois cliques em `instalar.bat` (uma vez) e depois em `PROGRAMA_CENARIOS.bat`. No terminal: `python programa_cenarios.py`.

## Modelos

| Modelo | Métodos | FS mínimo de partida |
| --- | --- | --- |
| Sapata | Vesić, Terzaghi, Meyerhof, Brinch Hansen do curso; ruptura geral ou local; nível d'água | 3,0 (NBR 6122) |
| Estaca | Aoki-Velloso, Décourt-Quaresma e Teixeira, com até duas camadas e viés do método | 2,0 (NBR 6122) |
| Tubulão | N_SPT (Alonso) ou teórico (Vesić), com ou sem fuste | 3,0 (NBR 6122) |
| Muro de arrimo | Tombamento, deslizamento, capacidade de carga da base e o conjunto dos três | 2,0; 1,5; 3,0 (NBR 11682) |
| Talude infinito | Percolação paralela à superfície | 1,5 (NBR 11682) |
| Fórmula própria | Escrita pelo usuário, com contas intermediárias | 1,5, editável |

Os mínimos vieram de fontes secundárias. Confira nas edições vigentes.

## Como a simulação funciona

1. **Mesmos sorteios.** Os números sorteados não dependem do cenário. Fixar uma variável não altera os sorteios das outras, mesmo que sejam correlacionadas com ela.
2. **Correlação.** Transformação de Nataf e decomposição de Cholesky, da Fase 1.
3. **Convergência.** Começa com 10 mil simulações e aumenta até o coeficiente de variação (CV) da estimativa da pf ficar abaixo de 10%.
4. **Falhas raras.** Se isso pedir mais que o máximo (500 mil), troca para a amostragem por importância, centrada no ponto de projeto do método de confiabilidade de primeira ordem (FORM). No conjunto de verificações, usa um centro por modo de falha. O resultado é comparado com a contagem direta e descartado se não bater.
5. **Limites físicos.** Valores impossíveis, como coesão negativa, são levados ao limite. O app avisa quando isso passa de 0,1% dos sorteios.
6. **Sensibilidade.** Tornado entre os quantis de 10% e 90%, com as outras entradas na média, e correlação de postos de Spearman.

## Decisões de modelagem

- **Terzaghi:** Nγ pela aproximação de Coduto (2001), porque o original é uma tabela.
- **Alonso (tubulão):** a tensão admissível N/30 (MPa) é multiplicada por 3 para chegar à ruptura. Supõe que a fórmula contém fator de segurança (FS) de 3.
- **Muro:** empuxo de Rankine, coesão do aterro desprezada, subpressão triangular quando há água, e o peso da sobrecarga só na capacidade de carga.
- **Viés do método (M):** fixo em 1 na sapata e no tubulão, por falta de fonte conferida. Com M fixo, a pf reflete só o solo e a carga, e fica otimista.
- **Teto do coeficiente de variação (CV):** 1,5, para pegar quem digita 20 no lugar de 0,20.

## Faixas de coeficiente de variação (CV) e correlação

| Parâmetro | Faixa | Fonte |
| --- | --- | --- |
| Peso específico | 3% a 20%, média de 9% | Phoon e Kulhawy (1999), em Jones, Kramer e Arduino (2002) |
| Ângulo de atrito efetivo | 4% a 12% (argila e silte); 5% a 11% (areia) | idem |
| N_SPT | 25% a 50% | idem |
| Coesão efetiva | 10% a 70% | Cherubini (2000), em Youssef Abdel Massih, Soubra e Low (2008) |
| Carga permanente e variável | 7% e 29% | curso, capítulo 8.1 |
| Correlação entre c' e φ' | -0,24 a -0,70 | vários autores, em Youssef Abdel Massih, Soubra e Low (2008) |

## Ligação com a Fase 2

A Fase 2 ainda não existe. O botão "Importar variáveis (CSV)" já lê o formato combinado: `variavel;media;cv;distribuicao`, com os símbolos do modelo (`c`, `phi`, `gama`, `N1`). O botão "Dados medidos" calcula média, coeficiente de variação (CV) e distribuição a partir de ensaios colados.

## Validação

| Caso | Referência | App |
| --- | --- | --- |
| FS linear com variáveis normais | solução exata, com pf de 5·10⁻³ a menos de 10⁻⁴ e até acima de 50% | dentro de 4 erros padrão; média, desvio e quantis conferem |
| Curso 7.4, sapata | 5,70% com 1.000 simulações; 5,94% com 2 milhões (Fase 0) | intervalo de 95% contém 5,94% |
| Curso 7.5, sapata | β = 1,5634; ponto de projeto (21,74; 21,04) | igual |
| Curso, x₁x₂ − x₃ | 42,5% | 42,5% ± 1% |
| Conjunto de dois modos independentes | solução exata | dentro de 10% com pf de 5·10⁻⁶ |
| Fatores de capacidade de carga | tabelas de Vesić, Terzaghi e Meyerhof | iguais; Nγ de Terzaghi com diferença de até 5% em φ de 30° |
| Muro com água | integração numérica independente | iguais |
| Estaca em terreno homogêneo | cálculo metro a metro da Fase 3 | igual |

Os testes estão em `testes/test_fase4_cenarios.py`.

## Limitações

Dúvidas a confirmar antes de usar em obra: [pendências](../pendencias.md).

- Sem recalque (Fase 6), ruptura global nem equilíbrio limite de taludes profundos (Fase 10).
- As entradas são médias do volume de solo envolvido. A redução de variância pela escala de flutuação vem na Fase 2.
- Abaixo de 1 em 1 milhão, a pf só serve para comparar cenários.

## Fontes consultadas

- Jones, Kramer e Arduino (2002), PEER 2002/16: https://peer.berkeley.edu/sites/default/files/0216_a._jones_s._kramer_p._arduino.pdf
- Youssef Abdel Massih, Soubra e Low (2008): https://hal.science/hal-01007245/document
- Fórmulas semiempíricas para tubulões, UFMG (2023): https://repositorio.ufmg.br/bitstream/1843/56081/3/TCC%20Leandro%20Chaves%20Caldas%20Pires%20-%20Vers%c3%a3o%20Final.pdf
- Mínimos da NBR 11682 para muros, UFRJ: http://repositorio.poli.ufrj.br/monografias/monopoli10010546.pdf
