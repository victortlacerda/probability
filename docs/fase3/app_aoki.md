# App do fator de segurança probabilístico de Aoki (Fase 3)

O app trata a resistência (R) e a solicitação (S) das estacas como duas populações estatísticas e calcula o índice de confiabilidade (β) e a probabilidade de falha (pf) do estaqueamento.

## Como abrir

Dois cliques em `instalar.bat` (uma vez) e depois em `PROGRAMA_AOKI.bat`. O programa abre uma página no navegador e calcula no próprio computador, sem internet. No terminal: `python programa_aoki.py`.

## Memória de cálculo

A aba "Memória de cálculo" gera PDF, Word e HTML na pasta `resultados`. A estaca mais crítica é calculada por extenso, com a equação, os valores substituídos e o resultado de cada passo. A formatação segue as normas de relatório técnico da ABNT (NBR 10719) e as de numeração, sumário, citações e referências. O gerador fica em `relatorio/` e serve às próximas fases.

## Arquivos de entrada

Os dados podem ser digitados na tela, colados do Excel ou abertos em CSV separado por ponto e vírgula, com vírgula ou ponto decimal. Há modelos em `dados/exemplo_aoki` (dados fictícios).

| Arquivo | Colunas |
| --- | --- |
| Sondagens | furo, x, y, cota_boca, profundidade, nspt, solo |
| Estacas | estaca, pilar, x, y e, opcional, comprimento |
| Cargas | pilar, carga_permanente, carga_variavel |
| Diário de cravação | estaca, peso_martelo, peso_estaca, altura_queda, nega_10_golpes |

Coordenadas, cotas e comprimentos em m, cargas e pesos em kN, nega em mm para 10 golpes. O N_SPT aceita `30/15`, convertido para 30 cm.

## Decisões de modelagem

1. **Viés do método.** A resistência prevista é multiplicada pela razão entre medido e previsto. Médias acima de 1 são limitadas a 1,00, a não ser que o usuário aceite o banco de dados regional.
2. **Dispersão da solicitação.** Soma a variação entre estacas com a incerteza da carga permanente (CV 0,07) e da variável (CV 0,29), valores do capítulo 8.1 do curso.
3. **Amostra de resistência.** Três valores por estaca: N_SPT da cota de apoio, de 1 m acima e de 1 m abaixo, com o fuste inalterado (Barros et al., 2010).
4. **Testes de aderência.** Usam só valores não repetidos. Estacas ligadas ao mesmo furo têm a mesma resistência prevista, e contá-las de novo distorceria os testes.
5. **pf global e pf por estaca.** A global vale para uma estaca sorteada ao acaso. A de cada estaca usa a resistência do furo mais próximo e não inclui a incerteza da distância.
6. **Monte Carlo do estaqueamento.** Sorteia estaca, resistência, viés e cargas, sem usar a curva global. É uma conferência da hipótese das duas populações, o que faltava no artigo de 2022.
7. **Nega.** As fórmulas dinâmicas superestimam a resistência. Por padrão, o app usa uma resistência estática equivalente: 2,0 vezes a carga dinâmica dividida pelo fator de segurança (FS) recomendado, 5 para Brix e 10 para Holandeses. É um critério deste projeto.

## Viés do método: valores iniciais

| Estaca | Método | Média medido/previsto | CV | Fonte |
| --- | --- | --- | --- | --- |
| Hélice contínua | Aoki-Velloso | 1,18 | 0,39 | Dantas (2018), 68 provas de carga, Recife |
| Hélice contínua | Décourt-Quaresma | 1,13 | 0,21 | Dantas (2018), 68 provas de carga, Recife |
| Pré-moldada | Aoki-Velloso | 1,01 | 0,17 | *Geotecnia* 135 (2015), 18 ensaios dinâmicos, Baixada Santista |
| Pré-moldada | Teixeira | 1,84 | 0,19 | *Geotecnia* 135 (2015), 18 ensaios dinâmicos, Baixada Santista |
| Demais | — | 1,00 | 0,30 | Sem calibração: valor de partida, a substituir na Fase 8 |

Dantas (2018) publica a razão inversa (previsto/medido: 0,98 com CV 0,39 e 0,92 com CV 0,21). A conversão supõe lognormal: média de 1/X igual a (1 + v²)/média de X, com o mesmo CV. Das duas colunas da tabela do autor foi usada a de maior CV. As razões da *Geotecnia* 135 foram calculadas neste projeto com os valores do quadro 9; vários ensaios dividem a mesma previsão, então o CV tende a ser baixo.

## NBR 6122

| Verificação | Critério no app |
| --- | --- |
| Fator de segurança (FS) global, sem prova de carga | 2,0 |
| Fator de segurança (FS) global, com provas de carga na fase de projeto | 1,6 |
| Resistência característica | Rk = mín(Rméd/ξ1; Rmín/ξ2), com carga admissível Rk/1,4 |

| Furos | 1 | 2 | 3 | 4 | 5 | 6 a 9 | 10 ou mais |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ξ1 | 1,42 | 1,35 | 1,33 | 1,31 | 1,29 | 1,27 | 1,27 |
| ξ2 | 1,42 | 1,27 | 1,23 | 1,20 | 1,15 | 1,13 | 1,11 |

Os fatores vieram de fontes secundárias (palestra do Instituto de Engenharia, 2023, e artigos sobre a edição de 2019), não do texto da norma. Confira na edição vigente. De 7 a 9 furos o app usa os valores de 6.

## Validação

| Caso | Publicado | App |
| --- | --- | --- |
| Barros et al. (2010), solução 1, normal | β = 4,22 | 4,21 |
| Barros et al. (2010), solução 2, normal | β = 2,48 | 2,49 |
| Batista, Rubatino e Duarte (2022), normal | β = 3,24; pf = 0,060% | 3,23; 0,062% |
| Curso 8.1, CV da carga total e do fator de segurança (FS) | 0,076 e 0,214 | 0,076 e 0,214 |
| Curso 8.2, FS médio de 2,5 | β = 4,22 | 4,23 com a fórmula do curso; 4,24 com a exata |

As diferenças na segunda casa vêm do arredondamento dos dados publicados. O artigo de 2022 é o citado no roteiro como Rubatino et al. (2020). No curso, a fórmula usa CV² do FS = vR² + vS², aproximação de primeira ordem; o app usa a expressão exata para lognormais, daí o 4,24.

Os artigos não trazem aqui as sondagens originais, então a validação cobre as fórmulas de confiabilidade. Os métodos semiempíricos foram conferidos com contas feitas à mão nos testes.

## Projeto inverso

A aba "Projeto inverso", da Fase 7, está descrita em [fase7/projeto_inverso.md](../fase7/projeto_inverso.md).

## Limitações

- Carga do pilar dividida igualmente entre as estacas, sem momentos, atrito negativo nem efeito de grupo.
- Teixeira (1996) não traz coeficientes para hélice contínua nem para escavada com lama; o app usa os de escavada e avisa.
- A Fase 2 ainda não existe: as sondagens entram direto por CSV e não há redução de variância nem remoção de tendência.
- O viés e a resistência do solo são tratados como independentes. O CV publicado do viés já contém parte da variação do solo, então a soma é conservadora.

## Fontes das tabelas e dos vieses

- UFPR, GEGEO. *Capacidade de carga axial de fundações profundas* (notas de aula): https://gegeo.ufpr.br/wp-content/uploads/2024/09/capacidade-de-carga-axial-de-fundacoes-profundas.pdf
- UFPR, GEGEO. Aula 7, fórmulas dinâmicas: https://gegeo.ufpr.br/wp-content/uploads/2024/09/aula7.pdf
- Ferreira, T. R.; Delalibera, R. G.; Silva, W. A. (2014). REEC, 8(3): https://revistas.ufg.br/reec/article/download/28149/16594/127760
- *Geotecnia* n.º 135 (2015), p. 89-113: https://impactum-journals.uc.pt/geotecnia/article/download/10400/7575/44287
- Dantas, P. D. U. (2018). Dissertação de mestrado, UFPE: https://repositorio.ufpe.br/bitstream/123456789/31100/1/DISSERTA%c3%87%c3%83O%20Pedro%20Daniel%20Uch%c3%b4a%20Dantas.pdf
- Instituto de Engenharia (2023). Palestra da Divisão Técnica de Geotecnia: https://www.institutodeengenharia.org.br/site/wp-content/uploads/2023/11/PALESTRA_IESP_DTG_22112023_3_compressed.pdf
