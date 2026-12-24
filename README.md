# Confiabilidade em geotecnia e fundações (geo-confiabilidade)

Biblioteca em Python e apps em página HTML para análise de confiabilidade em geotecnia e fundações: probabilidade de falha (pf), índice de confiabilidade (β) e fator de segurança (FS) tratados como variáveis aleatórias.

A teoria vem do curso *Probability Analysis in Civil Engineering* (Universidade de Tongji, icourse163) e da literatura brasileira sobre o fator de segurança probabilístico de Aoki.

## Estado atual

**Fases 0, 1, 3, 4, 5 e 7: concluídas.** As fases 2, 6 e 8 a 10 estão descritas em `docs/roteiro.md`.

| Fase | Entrega | Situação |
| --- | --- | --- |
| 0 | Caderno de equações, casos de validação e repositório | Concluída |
| 1 | Biblioteca central de confiabilidade (`nucleo`) | Concluída |
| 2 | Estatística geotécnica por camada (GeoPerfil) | Próxima |
| 3 | App do fator de segurança probabilístico de Aoki | Concluída, com sondagens por CSV até a Fase 2 |
| 4 | App de Monte Carlo de cenários do fator de segurança (FS) | Concluída |
| 5 | Comparador de métodos de confiabilidade e caderno dos capítulos 4 e 5 | Concluída |
| 6 | Recalque e contenções probabilísticas | — |
| 7 | Projeto inverso, custo × risco e bloco de coroamento como sistema | Concluída, com escala de flutuação de literatura até a Fase 2 |
| 8 a 10 | Calibração, atualização bayesiana, superfície de resposta | — |

## Estrutura

```
nucleo/      distribuições, Monte Carlo, método de primeira ordem pela média (FOSM),
             estimativas pontuais (PEM), método avançado de primeira ordem (FORM),
             sistemas, atualização bayesiana, superfície de resposta (RSM)
geotecnia/   capacidade de estacas, sapatas, recalque, muros, taludes
apps/        apps em página HTML com servidor Python local (um por fase)
relatorio/   gerador de memórias de cálculo no padrão da ABNT (PDF, Word e HTML)
dados/       sondagens e banco de provas de carga
testes/      casos de validação do curso e da literatura, com resultado esperado
docs/fase0/  caderno de equações, mapa do curso, bibliografia e script de conferência
docs/fase1/  guia da biblioteca nucleo (métodos, equações, limitações)
docs/fase3/  guia do app de Aoki (entradas, decisões, validação, fontes)
docs/fase4/  guia do app de Monte Carlo de cenários
docs/fase5/  guia do comparador de métodos
docs/fase7/  projeto inverso, custo × risco e bloco como sistema
cadernos/    caderno Jupyter com os exemplos dos capítulos 4 e 5
docs/pendencias.md  dúvidas em aberto, a confirmar antes de usar em obra
exemplos/    estaca e talude infinito, prontos para rodar
backup/      cópias da fase 0 e da fase 1 como estavam antes da junção (não instalar)
```

## Uso da biblioteca

```python
from nucleo import Variavel, analisar

R = Variavel('lognormal', media=1200, cv=0.30)   # resistência da estaca, kN
S = Variavel('normal', media=600, cv=0.10)       # carga no topo, kN
res = analisar(lambda R, S: R - S, {'R': R, 'S': S},
               metodos=['fosm', 'pem', 'form', 'monte_carlo'])
print(res.tabela())
```

Guia completo em [docs/fase1/nucleo.md](docs/fase1/nucleo.md) e referência das funções em [docs/API.md](docs/API.md).

## App do fator de segurança probabilístico de Aoki (Fase 3)

Dois cliques em `instalar.bat` (uma vez) e em `PROGRAMA_AOKI.bat`. Abre uma página HTML no navegador, como os apps de contenção, e gera a memória de cálculo passo a passo em PDF, Word e HTML, no padrão da ABNT. Guia em [docs/fase3/app_aoki.md](docs/fase3/app_aoki.md). O exemplo em `dados/exemplo_aoki` é fictício.

## App de Monte Carlo de cenários (Fase 4)

Dois cliques em `PROGRAMA_CENARIOS.bat`. Simula o fator de segurança (FS) de sapata, estaca, tubulão, muro de arrimo, talude infinito ou de uma fórmula escrita pelo usuário, e compara cenários como nível d'água alto e carga máxima. Gera memória de cálculo em PDF, Word e HTML, amostras em CSV e configuração em JSON. Guia em [docs/fase4/app_cenarios.md](docs/fase4/app_cenarios.md). Antes de usar em obra, veja as [pendências](docs/pendencias.md).

## Comparador de métodos de confiabilidade (Fase 5)

Dois cliques em `PROGRAMA_COMPARADOR.bat`. Resolve o mesmo problema pelo método de primeira ordem pela média (FOSM), pelas estimativas pontuais (PEM), pelo método avançado de primeira ordem (FORM) e por Monte Carlo, e mostra o erro e o custo de cada um. Traz a animação do ponto de projeto, que pode ser salva em GIF, os fatores de sensibilidade, a demonstração da falta de invariância e os fatores parciais. Guia em [docs/fase5/app_comparador.md](docs/fase5/app_comparador.md).

O [caderno dos capítulos 4 e 5](cadernos/capitulos_4_e_5.ipynb) abre direto no GitHub, já com os resultados. Para rodar, dois cliques em `ABRIR_CADERNO.bat`.

## Projeto inverso, custo × risco e bloco como sistema (Fase 7)

Aba "Projeto inverso" no `PROGRAMA_AOKI.bat`: parte do índice de confiabilidade (β) alvo e devolve o comprimento ou o diâmetro da estaca, compara com o fator de segurança (FS) da norma e acha o menor custo total esperado. Gera memória de cálculo própria. O tubulão está no app [tubulao](https://github.com/victortlacerda/tubulao) e o bloco como sistema, no [blocos-coroamento](https://github.com/victortlacerda/blocos-coroamento). Guia e resultados em [docs/fase7/projeto_inverso.md](docs/fase7/projeto_inverso.md).

## Documentos da Fase 0

- [Caderno de equações](docs/fase0/caderno_de_equacoes.md): uma seção por método, com equação, hipóteses, exemplo do curso e valor conferido.
- [Casos de validação](testes/casos_validacao.yaml): 25 casos em formato lido pelos testes automáticos.
- [Mapa do curso](docs/fase0/mapa_do_curso.md): conteúdo de cada capítulo, onde entra no roteiro e o que falta extrair dos vídeos.
- [Bibliografia](docs/fase0/bibliografia.md): referências brasileiras e internacionais.
- [Banco de provas de carga](dados/provas_de_carga/README.md): modelo de planilha para começar a coletar dados (Fase 8).

## Princípios

- Uma biblioteca, vários apps: nenhum app reimplementa estatística.
- Validar antes de publicar: cada método reproduz exemplos resolvidos (`testes/`).
- Termo por extenso antes da sigla em telas, relatórios e documentação, por exemplo fator de segurança (FS).
- Cor de destaque dos apps: azul rgb(21, 102, 209).

## Instalação para desenvolvimento

No Windows, dois cliques em `instalar.bat` e depois em `rodar_testes.bat`. Ou, no terminal:

```bash
pip install -e ".[dev]"
pytest
```

## Artigos das obras simuladas

Dois cliques em `GERAR_ARTIGOS_OBRAS.bat` refazem os cálculos e geram cinco artigos em PDF, Word e HTML, em [`artigos/obras_simuladas/saida`](artigos/obras_simuladas/saida): sapatas, estacas, muro de arrimo, cortina de estacas e talude. O motor da cortina em balanço está em `geotecnia/cortinas.py`.
