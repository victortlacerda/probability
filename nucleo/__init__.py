"""nucleo — biblioteca central de confiabilidade em geotecnia e fundações.

Recebe uma função de desempenho :math:`g(\\mathbf{X})` e variáveis aleatórias e
devolve a probabilidade de falha (pf) e o índice de confiabilidade (β) pelos
métodos FOSM, PEM (Rosenblueth), FORM (HL-RF), Monte Carlo e amostragem por
importância, além de ajuste de distribuições, amostragem correlacionada
(Cholesky + Nataf) e confiabilidade de sistemas.

Uso básico::

    from nucleo import Variavel, analisar
    R = Variavel('lognormal', media=1200, cv=0.30)
    S = Variavel('normal', media=600, cv=0.10)
    res = analisar(lambda R, S: R - S, {'R': R, 'S': S},
                   metodos=['fosm', 'pem', 'form', 'monte_carlo'])
    print(res.tabela())
"""
from .ajuste import ResultadoAjuste, ajustar, estatistica_ad, tabela_ajuste
from .amostragem import amostrar, normais_padrao, transformada_inversa
from .analise import METODOS, Resultado, analisar
from .cenarios import CONJUNTO, Cenario, Motor, ResultadoCenario, ResultadoSaida
from .comparador import (Comparacao, FatorParcial, Forma, Linha, comparar, comparar_formas, fatores_parciais, pf_exata_R_S,
                         superficie_2d)
from .distribuicoes import TIPOS, Variavel
from .form import form
from .formula import Formula
from .fs_probabilistico import (Decomposicao, beta_fs, cv_carga_total, cv_produto, decompor_fs,
                                fs_para_beta, pf_fs)
from .importancia import amostragem_importancia
from .inverso import Raiz, conferir, custo_esperado, menor_que_atende
from .momentos import fosm, pem
from .monte_carlo import beta_de_pf, intervalo_clopper_pearson, monte_carlo, n_necessario
from .planejamento import PLANOS, composto_central, estrela, planejar
from .problema import FuncaoDesempenho, Problema, ResultadoMetodo, matriz_correlacao
from .sistemas import correlacao_modos, g_paralelo, g_serie, paralelo, phi2, serie
from .superficie_resposta import EstudoRSM, Superficie, superficie_resposta
from .transformacao import Nataf, correlacao_nataf

__version__ = "0.4.0"

__all__ = [
    "Variavel", "TIPOS", "analisar", "Resultado", "METODOS", "Problema",
    "FuncaoDesempenho", "ResultadoMetodo", "matriz_correlacao",
    "ajustar", "ResultadoAjuste", "estatistica_ad", "tabela_ajuste",
    "amostrar", "normais_padrao", "transformada_inversa", "Nataf", "correlacao_nataf",
    "monte_carlo", "amostragem_importancia", "fosm", "pem", "form",
    "beta_de_pf", "intervalo_clopper_pearson", "n_necessario",
    "beta_fs", "pf_fs", "fs_para_beta", "cv_carga_total", "cv_produto", "decompor_fs",
    "Decomposicao", "serie", "paralelo", "phi2", "correlacao_modos", "g_serie", "g_paralelo",
    "Motor", "Cenario", "ResultadoCenario", "ResultadoSaida", "CONJUNTO", "Formula",
    "comparar", "Comparacao", "Linha", "comparar_formas", "Forma", "fatores_parciais", "FatorParcial", "pf_exata_R_S", "superficie_2d",
    "menor_que_atende", "Raiz", "conferir", "custo_esperado",
    "PLANOS", "composto_central", "estrela", "planejar", "EstudoRSM", "Superficie", "superficie_resposta",
]
