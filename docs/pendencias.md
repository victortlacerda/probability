# Pendências e dúvidas em aberto

Lista do que falta confirmar antes de usar os apps em obra. Ao resolver um item, marque com `[x]` e anote a data, a decisão e a fonte.

## Fase 7: projeto inverso, custo × risco e bloco como sistema

### Decisões do responsável técnico

- [ ] **Ruptura frágil ou dúctil da estaca.** A tela do bloco abre em ruptura frágil, leitura literal do roteiro ("as restantes suportam a carga"). Ruptura do solo costuma ser mais próxima da dúctil; ruptura estrutural, da frágil.
  *Efeito:* com estacas independentes, muda a probabilidade de falha (pf) do bloco de 6 estacas de 5,4% para 0,002%. Com correlação realista, de 5,7% para 3,9%.
- [ ] **Erro do método comum às estacas do bloco.** O app supõe correlação total para essa parcela. É a hipótese que mais reduz o ganho de redundância.
- [ ] **Coeficiente de variação (CV) do viés no tubulão e no bloco.** Usa 0,30, valor de partida sem calibração. Substituir na Fase 8.
- [ ] **Custos.** Os valores preenchidos são exemplos inventados. Informar os da obra, principalmente o custo da falha, que define o comprimento de menor custo.
- [ ] **Alvo de confiabilidade.** A tela abre em 2,33 (pf de 1%). Com 3,09, o exemplo não tem solução até o fim das sondagens com diâmetro de 0,40 m.

### A conferir

- [ ] **Escala de flutuação horizontal de 50 m.** Valor de literatura para ensaio de cone (3 a 80 m, média de 47,9 m), lido em fonte secundária que cita Kulhawy e Phoon (1996). A Fase 2 deve estimar a do terreno.
- [ ] **NBR 6122, travamento de blocos de 1 e 2 estacas.** Os avisos do app seguem a prática usual. Conferir o texto na edição vigente.
- [ ] **Teste no Windows:** aba "Projeto inverso" do `PROGRAMA_AOKI.bat` e as páginas novas dos apps tubulao e blocos-coroamento.

## Fase 5: comparador de métodos

- [ ] **Diferença aceita no índice de confiabilidade (β).** O app chama um método de suficiente quando a diferença para a referência é de até 0,10. É uma escolha deste projeto, sem fonte normativa.
  *Como resolver:* definir o valor que você quer defender em aula e nos artigos. Muda no grupo Critérios da tela.
- [ ] **Valores nominais dos fatores parciais.** Sem valor informado, o app usa a média. Para a Fase 8, decidir quais valores característicos usar em cada parâmetro.
- [ ] **Fator parcial do ângulo de atrito.** O app aplica o fator à tangente do ângulo. O curso não trata desse caso.
  *Como resolver:* confirmar na norma que for a base da calibração da Fase 8.
- [ ] **Nomes de variáveis do curso.** No pilar (4.1), D, L e W foram lidos como carga permanente, sobrecarga e vento. No problema 1 da prova, Y e Z foram lidos como tensão de escoamento e módulo resistente. É interpretação das letras e não muda os números.
  *Como resolver:* conferir nos slides. Código: `geotecnia/exemplos_curso.py`.
- [ ] **Muro, conjunto de verificações.** O método avançado de primeira ordem (FORM) só enxerga o modo de falha mais próximo e pode dar probabilidade de falha (pf) menor que a real.
  *Como resolver:* os limites de sistema em série entram na Fase 6B. Até lá, use a referência por simulação.
- [ ] **Busca do ponto de projeto com muitas variáveis.** A conferência usa 20 mil direções sorteadas e pode deixar passar um ponto mais próximo.
  *Como resolver:* comparar sempre com a simulação.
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

## Fase 0: curso

- [ ] **Vídeos 8.4 e 12.3.** Podem explicar os dois resultados que não foram reproduzidos: o índice de confiabilidade (β) do código antigo de Xangai e o gráfico da viga. Detalhes em `testes/casos_validacao.yaml`.

## Artigos das obras simuladas

- [ ] **Hipóteses a substituir por dados:** erro do método na sapata (CV de 0,30), no empuxo passivo da cortina (CV de 0,15), escala de flutuação de 50 m nos blocos, espessura e saturação da camada rasa do talude e todos os custos.
- [ ] **Muro sem erro de modelo.** A probabilidade de falha (pf) do deslizamento sai otimista até haver uma fonte para ele.
- [ ] **Não calculados, por falta de módulo:** recalque de sapatas e estacas, deslocamento da cortina e estabilidade global do muro e da cortina (fases 2, 6, 8 e 9).
- [ ] **NBR 6122, NBR 6118 e NBR 11682:** conferir na edição vigente os mínimos citados nos artigos.
- [ ] **Superfície de resposta (Fase 10).** Aqui está só o núcleo dela, com uma segunda tentativa do FORM para superfícies curvas. Ao juntar com a versão completa da Fase 10, manter essa mudança em `nucleo/superficie_resposta.py`.
