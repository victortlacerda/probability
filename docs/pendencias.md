# Pendências e dúvidas em aberto

Lista do que falta confirmar antes de usar os apps em obra. Ao resolver um item, marque com `[x]` e anote a data, a decisão e a fonte.

## Fase 5: comparador de métodos

- [ ] **Diferença aceita no índice de confiabilidade (β).** O app chama um método de suficiente quando a diferença para a referência é de até 0,10. É uma escolha deste projeto, sem fonte normativa.
  *Como resolver:* definir o valor que você quer defender em aula e nos artigos. Muda no grupo Critérios da tela.
- [ ] **Valores nominais dos fatores parciais.** Sem valor informado, o app usa a média. Para a Fase 8, decidir quais valores característicos usar em cada parâmetro.
- [ ] **Teste no Windows:** executar `PROGRAMA_COMPARADOR.bat` e `ABRIR_CADERNO.bat`. Até aqui o app só foi usado em Linux.

## Fase 4: Monte Carlo de cenários

### Decisões do responsável técnico

- [ ] **Tubulão pelo N_SPT (índice de resistência à penetração): fator de segurança (FS) embutido na fórmula de Alonso.**
  O app supõe que a tensão admissível N/30 (MPa) já contém fator de segurança (FS) de 3 e a multiplica por 3 para chegar à ruptura: σr = 100 N (kPa), com N até 18.
  *Efeito:* se o valor embutido for menor, por exemplo 2, a resistência e o fator de segurança (FS) calculados caem na mesma proporção (2/3).
  *Como resolver:* confirmar no livro de Alonso (1983) ou com provas de carga. Código: `geotecnia/tubuloes.py`.
- [ ] **Sapata e tubulão: viés do método (M), que é a resistência real dividida pela calculada.**
  Está fixo em 1, sem variação, porque não foi encontrada fonte segura.
  *Efeito:* a probabilidade de falha (pf) sai otimista. O exemplo da sapata dá 1 em 1,3 bilhão. Valores assim só servem para comparar cenários.
  *Como resolver:* obter média e coeficiente de variação (CV, desvio padrão dividido pela média) de provas de carga em placa ou de banco de dados publicado, e preencher a entrada M na tela. Valor de partida: `geotecnia/modelos_fs.py`.

### Conferir na norma vigente

Os valores abaixo vieram de fontes secundárias, não do texto das normas.

- [ ] **NBR 6122** (projeto e execução de fundações): fator de segurança (FS) mínimo de 3,0 para sapata e base de tubulão e de 2,0 para estaca por método semiempírico.
- [ ] **NBR 6122:** limite da resistência de ponta à resistência lateral em estacas não cravadas.
- [ ] **NBR 11682** (estabilidade de encostas): mínimos de 2,0 no tombamento, 1,5 no deslizamento e 3,0 na capacidade de carga da base de muros.
- [ ] **NBR 11682:** mínimo de 1,5 para talude. Depende do nível de segurança exigido no local.

### Desenvolvimento e teste

- [ ] **Ligação com a Fase 2** (estatística das sondagens por camada). A fase ainda não existe e não há o botão que traz os valores dela. Por enquanto, o app importa uma tabela CSV com `variavel;media;cv;distribuicao` ou calcula os valores a partir de ensaios colados.
- [ ] **Teste no Windows:** executar `instalar.bat` e `PROGRAMA_CENARIOS.bat` e gerar uma memória de cálculo. Até aqui o app só foi usado em Linux.

## Fase 3: fator de segurança probabilístico de Aoki

- [ ] **NBR 6122:** conferir na edição vigente os fatores usados na verificação, que também vieram de fontes secundárias. Detalhes em [fase3/app_aoki.md](fase3/app_aoki.md).
- [ ] **Viés do método:** trocar os valores publicados pelos das provas de carga próprias, se houver.
