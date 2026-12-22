# Fase 7: projeto inverso, custo × risco e bloco como sistema

| Parte | Onde está | O que responde |
| --- | --- | --- |
| 7A e 7B, estacas | App de Aoki, aba "Projeto inverso" (`PROGRAMA_AOKI.bat`) | Qual comprimento ou diâmetro atinge o índice de confiabilidade (β) alvo e qual tem o menor custo total esperado |
| 7A e 7B, tubulões | App [tubulao](https://github.com/victortlacerda/tubulao), página "Projeto inverso e custo × risco" | Qual diâmetro da base e qual cota de apoio |
| 7C | App [blocos-coroamento](https://github.com/victortlacerda/blocos-coroamento), página "O bloco como sistema de estacas" | Qual a probabilidade de falha (pf) do bloco |

O cálculo em Python fica em `nucleo/inverso.py`, `geotecnia/projeto_inverso.py` e `geotecnia/bloco_sistema.py`. Os apps de tubulão e de blocos são páginas sem servidor, então levam uma versão em JavaScript, conferida contra a de Python na página Validação de cada um.

## 7A: projeto inverso

Função de desempenho, com V a variação do solo (média 1) e M o viés do método:

$$g = \bar R(x)\,V\,M - G - Q$$

1. Para cada geometria x, $\bar R$ e o coeficiente de variação (CV) de V saem de todas as sondagens.
2. O método avançado de confiabilidade de primeira ordem (FORM) dá β(x).
3. A varredura acha o intervalo em que a curva cruza o alvo, e a bisseção acha o ponto. O valor adotado é o primeiro da faixa que atende.
4. O ponto final é conferido por Monte Carlo ou, com probabilidade de falha (pf) abaixo de 1 em 10 mil, por amostragem por importância.
5. O resultado é comparado com o fator de segurança (FS) global e com a resistência característica da NBR 6122.

O app avisa quando β volta a cair abaixo do alvo em geometrias maiores, o que acontece se a ponta passa por solo mais fraco.

**Quando o projeto por confiabilidade encurta a estaca.** O roteiro previa ganho em terreno homogêneo. O cálculo mostra que não basta o solo ser homogêneo: conta a dispersão total, do solo e do método. No exemplo, com alvo de 2,33, a virada ocorre com CV de 0,28. Como o método de Aoki-Velloso em hélice contínua tem CV de 0,39 no banco usado, a confiabilidade alonga a estaca de 15,0 m para 17,5 m, embora o solo varie só 0,11. Provas de carga, que reduzem o CV do método, são o caminho para encurtar.

**Tubulão.** Tensão de ruptura de 100 N (kPa), com N médio da cota de apoio até duas vezes o diâmetro da base e limitado a 18. Base com altura de até 2 m. O peso próprio entra na carga, e o atrito do fuste é desprezado.

## 7B: custo × risco

$$E[C] = C_0(x) + p_f(x)\,C_f$$

$C_0$ soma estaca, bloco e mobilização; $C_f$ soma reforço, atraso e dano. Tudo por estaca (ou por tubulão). Os custos que vêm preenchidos são exemplos, não preços de mercado. Bloco e mobilização não mudam a posição do mínimo. O ponto de menor custo não substitui o fator de segurança (FS) da norma, e o app avisa quando não o atende.

## 7C: bloco como sistema

1. A carga de cada estaca vem do bloco rígido, com momentos proporcionais à carga.
2. A carga cresce e as estacas rompem uma a uma. A rompida mantém uma fração ψ da resistência: 0 é ruptura frágil, 1 é dúctil.
3. Com o giro travado, a carga perdida se divide igualmente. Com o giro livre, as restantes têm de equilibrar carga e momentos só com compressão.
4. A capacidade T é a maior carga em equilíbrio. Com carga centrada e giro travado:

$$T = \max_k\left[(n-k+1)R_{(k)} + \psi\sum_{j<k}R_{(j)}\right]$$

5. A correlação do solo entre estacas é $\rho = \exp(-2d/\theta_h)$. O erro do método é comum às estacas do bloco.

### Resultado: probabilidade de falha (pf) do bloco

Fator de segurança (FS) 2,0; CV de 0,08 na carga, 0,30 no método e 0,20 no solo; estacas a 1,20 m; escala de flutuação de 50 m; giro travado.

| Estacas | Frágil, independentes | Frágil, correlação pela distância | Dúctil, independentes | Dúctil, correlação pela distância | Correlação total |
| --- | --- | --- | --- | --- | --- |
| 1 | 4,0% | 4,0% | 4,0% | 4,0% | 4,0% |
| 2 | 4,7% | 4,6% | 0,62% | 4,0% | 4,0% |
| 3 | 5,0% | 4,9% | 0,12% | 4,0% | 4,0% |
| 4 | 5,2% | 5,2% | 0,028% | 3,9% | 4,0% |
| 6 | 5,4% | 5,7% | 0,0022% | 3,9% | 4,0% |

**Leitura.** O ganho grande de redundância só aparece com estacas independentes e ruptura dúctil. Com correlação realista ele quase some, porque o erro do método e o solo são os mesmos para todas. Com ruptura frágil, mais estacas chegam a piorar o bloco: há mais chances de uma romper, e as outras não aguentam a sobrecarga com fator de segurança (FS) 2,0. Tratar as estacas do bloco como independentes, como nos artigos de Barros et al. (2010) e de Batista, Rubatino e Duarte (2022), superestima muito a segurança do bloco se a ruptura for dúctil.

Blocos de 1 e 2 estacas pedem mais cuidado porque dependem das vigas de travamento: com 1 estaca não há para onde a carga ir; com 2, a perda de uma dobra a carga na outra. Sem travamento, blocos de 2 e 3 estacas falham na primeira ruptura.

## Validação

| Verificação | Resultado |
| --- | --- |
| Correlação total: pf do bloco igual à da estaca isolada com a carga média (2, 3, 4 e 6 estacas; frágil, intermediária e dúctil; giro travado e livre) | Igual, erro menor que 1 em 1 bilhão |
| Independentes e frágil: sistema em paralelo com redistribuição, solução exata de Daniels (1945) | Dentro do erro da simulação |
| Independentes e dúctil, 2 estacas: soma das resistências por integração numérica | Dentro do erro da simulação |
| Daniels para 2 estacas: álgebra de eventos do capítulo 1 | Igual |
| Giro livre e dúctil: capacidade máxima por programação linear | Igual com 4 estacas; com 6 estacas, até 7% menor, a favor da segurança |
| FORM do projeto inverso: fórmula fechada lognormal e normal | Igual na sexta casa |
| JavaScript × Python: 162 combinações do bloco e o exemplo do tubulão | Dentro do erro da simulação; iguais no tubulão |

O paralelo clássico, em que a probabilidade é o produto das probabilidades de cada estaca, não serve para o bloco porque ignora a redistribuição. Ele é só o limite inferior.

## Limitações

- O projeto inverso trata uma estaca de referência, não o bloco como sistema.
- O bloco não inclui efeito de grupo, atrito negativo, ruptura por tração nem ruptura estrutural.
- A correlação pela distância usa um valor de literatura para a escala de flutuação até a Fase 2 existir.
- As distribuições do tubulão e do bloco são lognormais.

## Referências

- Daniels, H. E. (1945). The statistical theory of the strength of bundles of threads. *Proceedings of the Royal Society of London A*, 183, 405-435.
- Vanmarcke, E. H. (1977). Probabilistic modeling of soil profiles. *Journal of the Geotechnical Engineering Division*, 103(11), 1227-1246.
- Phoon, K. K.; Kulhawy, F. H. (1999). Characterization of geotechnical variability. *Canadian Geotechnical Journal*, 36(4), 612-624.
- Zhang, L.; Tang, W. H.; Ng, C. W. W. (2001). Reliability of axially loaded driven pile groups. *Journal of Geotechnical and Geoenvironmental Engineering*, 127(12), 1051-1060.
- Alonso, U. R. *Exercícios de fundações*. São Paulo: Blucher.
