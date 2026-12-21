"""Definição do problema de confiabilidade e do formato dos resultados.

A função de desempenho (ou margem de segurança) é :math:`g(\\mathbf{X})`; a
falha ocorre quando :math:`g(\\mathbf{X}) < \\text{limite}` (padrão 0). Com
``limite=1`` a mesma função pode devolver um fator de segurança (FS), como o
do Slide ou do Plaxis.
"""
from __future__ import annotations

import inspect
from dataclasses import dataclass, field

import numpy as np

from .distribuicoes import Variavel
from .transformacao import Nataf


class FuncaoDesempenho:
    """Embrulha a função do usuário para avaliar muitos pontos de uma vez.

    A função recebe as variáveis por nome, ex. ``lambda R, S: R - S``. Se ela
    aceitar vetores NumPy, é chamada uma vez por lote (rápido); senão é chamada
    ponto a ponto (útil quando cada avaliação roda Slide ou Plaxis). O número
    total de avaliações fica em :attr:`n_avaliacoes`.
    """

    def __init__(self, g, nomes, limite: float = 0.0, vetorizada: bool | None = None):
        if not callable(g):
            raise TypeError("g deve ser uma função.")
        self.g = g
        self.nomes = list(nomes)
        self.limite = float(limite)
        self.vetorizada = vetorizada
        self.n_avaliacoes = 0
        try:
            params = inspect.signature(g).parameters
        except (TypeError, ValueError):
            params = None  # funções sem assinatura legível: não verifica
        if params is not None:
            aceita_kwargs = any(p.kind == p.VAR_KEYWORD for p in params.values())
            faltando = [n for n in self.nomes if n not in params]
            if faltando and not aceita_kwargs:
                raise ValueError(f"A função g não tem os argumentos {faltando}; "
                                 f"os nomes devem coincidir com as chaves das variáveis.")

    def _ponto(self, linha):
        return float(self.g(**{n: float(v) for n, v in zip(self.nomes, linha)}))

    def _laco(self, X):
        return np.array([self._ponto(l) for l in X])

    def __call__(self, X) -> np.ndarray:
        """Avalia :math:`g(\\mathbf{x}) - \\text{limite}` para cada linha de ``X`` (n, d)."""
        X = np.atleast_2d(np.asarray(X, float))
        n = X.shape[0]
        self.n_avaliacoes += n
        if self.vetorizada is None:
            self.vetorizada = self._testar_vetorizacao(X)
        if self.vetorizada:
            out = self.g(**{nm: X[:, i] for i, nm in enumerate(self.nomes)})
            out = np.broadcast_to(np.asarray(out, float), (n,)).copy()
        else:
            out = self._laco(X)
        return out - self.limite

    def _testar_vetorizacao(self, X):
        amostra = X[: min(3, len(X))]
        try:
            out = self.g(**{nm: amostra[:, i] for i, nm in enumerate(self.nomes)})
            out = np.asarray(out, float)
            if out.shape not in ((len(amostra),), ()):
                return False
            out = np.broadcast_to(out, (len(amostra),))
            ref = self._laco(amostra)
            return bool(np.allclose(out, ref, rtol=1e-10, atol=1e-12, equal_nan=True))
        except Exception:
            return False


def matriz_correlacao(nomes, correlacao) -> np.ndarray | None:
    """Monta a matriz de correlação a partir de um dicionário ou de uma matriz.

    Aceita ``{('c', 'phi'): -0.5}`` (pares não citados = 0) ou uma matriz
    (d, d) na ordem das variáveis.
    """
    if correlacao is None:
        return None
    d = len(nomes)
    if isinstance(correlacao, dict):
        R = np.eye(d)
        idx = {n: i for i, n in enumerate(nomes)}
        for (a, b), r in correlacao.items():
            if a not in idx or b not in idx:
                raise KeyError(f"Variável desconhecida no par ({a!r}, {b!r}).")
            R[idx[a], idx[b]] = R[idx[b], idx[a]] = float(r)
        return R
    R = np.asarray(correlacao, float)
    if R.shape != (d, d):
        raise ValueError(f"A matriz de correlação deve ser {d}x{d}.")
    return R


class Problema:
    """Problema de confiabilidade: função de desempenho + variáveis aleatórias.

    Parâmetros
    ----------
    g : callable
        Função de desempenho com argumentos nomeados iguais às chaves de ``variaveis``.
    variaveis : dict[str, Variavel]
    correlacao : dict ou array, opcional
        Correlações entre variáveis físicas (ver :func:`matriz_correlacao`).
    limite : float
        Falha quando ``g < limite``. Use 1 se ``g`` devolver um fator de segurança (FS).
    vetorizada : bool, opcional
        Força (``True``) ou impede (``False``) chamadas vetorizadas de ``g``.
    """

    def __init__(self, g, variaveis: dict, correlacao=None, limite: float = 0.0,
                 vetorizada: bool | None = None):
        if not variaveis:
            raise ValueError("Informe ao menos uma variável aleatória.")
        for k, v in variaveis.items():
            if not isinstance(v, Variavel):
                raise TypeError(f"A variável {k!r} deve ser uma Variavel.")
            if v.nome is None:
                v.nome = k
        self.nomes = list(variaveis)
        self.variaveis = variaveis
        self.R = matriz_correlacao(self.nomes, correlacao)
        self.nataf = Nataf([variaveis[n] for n in self.nomes], self.R)
        self.g = FuncaoDesempenho(g, self.nomes, limite, vetorizada)
        self.limite = float(limite)

    @property
    def d(self) -> int:
        """Número de variáveis aleatórias."""
        return len(self.nomes)

    def G_u(self, U) -> np.ndarray:
        """Função de desempenho no espaço normal padrão: :math:`G(\\mathbf{u}) = g(T^{-1}(\\mathbf{u}))`."""
        return self.g(self.nataf.u_para_x(U))


@dataclass
class ResultadoMetodo:
    """Resultado de um método de confiabilidade.

    Atributos
    ---------
    metodo : str
    beta : float
        Índice de confiabilidade :math:`\\beta`.
    pf : float
        Probabilidade de falha :math:`p_f`.
    tempo : float
        Tempo de execução em segundos.
    n_avaliacoes : int
        Número de avaliações da função de desempenho.
    detalhes : dict
        Informações próprias de cada método (também acessíveis como atributos,
        ex.: ``res.alfa`` no FORM, ``res.cv_pf`` no Monte Carlo).
    """
    metodo: str
    beta: float
    pf: float
    tempo: float = 0.0
    n_avaliacoes: int = 0
    detalhes: dict = field(default_factory=dict)

    def __getattr__(self, nome):
        det = self.__dict__.get("detalhes", {})
        if nome in det:
            return det[nome]
        raise AttributeError(nome)

    def __repr__(self):
        return (f"ResultadoMetodo({self.metodo}: beta={self.beta:.4f}, pf={self.pf:.4e}, "
                f"avaliacoes={self.n_avaliacoes}, tempo={self.tempo:.3f} s)")
