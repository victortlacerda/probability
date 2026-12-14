# Confiabilidade em geotecnia e fundações (geo-confiabilidade)

Biblioteca em Python e apps em Streamlit para análise de confiabilidade em geotecnia e fundações: probabilidade de falha (pf), índice de confiabilidade (β) e fator de segurança (FS) tratados como variáveis aleatórias.

A teoria vem do curso *Probability Analysis in Civil Engineering* (Universidade de Tongji, icourse163) e da literatura brasileira sobre o fator de segurança probabilístico de Aoki.

## Estado atual

**Fase 0 — preparação: concluída.** As fases 1 a 10 estão descritas em `docs/roteiro.md`.

| Fase | Entrega | Situação |
| --- | --- | --- |
| 0 | Caderno de equações, casos de validação e repositório | Concluída |
| 1 | Biblioteca central de confiabilidade (`nucleo`) | Próxima |
| 2 | Estatística geotécnica por camada (GeoPerfil) | — |
| 3 | App do fator de segurança probabilístico de Aoki | — |
| 4 a 10 | Monte Carlo de cenários, comparador, recalque e contenções, projeto inverso, calibração, atualização bayesiana, superfície de resposta | — |

## Estrutura

```
nucleo/      distribuições, Monte Carlo, método de primeira ordem pela média (FOSM),
             estimativas pontuais (PEM), método avançado de primeira ordem (FORM),
             sistemas, atualização bayesiana, superfície de resposta (RSM)
geotecnia/   capacidade de estacas, sapatas, recalque, muros, taludes
apps/        apps em Streamlit (um por fase)
dados/       sondagens e banco de provas de carga
testes/      casos de validação do curso e da literatura, com resultado esperado
docs/fase0/  caderno de equações, mapa do curso, bibliografia e script de conferência
```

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

```bash
pip install -e ".[dev]"
pytest
```
