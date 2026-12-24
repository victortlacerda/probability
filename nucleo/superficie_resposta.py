r"""Método da superfície de resposta (RSM, capítulo 6), inclusive iterativo.

Troca um programa caro (Slide, PLAXIS) por um polinômio de segundo grau ajustado a poucas rodadas:

.. math::
   \hat g(\mathbf{z}) = b_0 + \sum_i b_i z_i + \sum_i b_{ii} z_i^2 + \sum_{i<j} b_{ij} z_i z_j,
   \qquad z_i = \frac{x_i - c_i}{s_i}, \qquad \mathbf{b} = (\mathbf{X}^T\mathbf{X})^{-1}\mathbf{X}^T\mathbf{y}

O procedimento é o de Bucher e Bourgund (1990), com o planejamento composto central no lugar da estrela:

1. planejar em torno das medianas (origem do espaço normal padrão) e rodar o programa;
2. ajustar o polinômio e achar o ponto de projeto com o FORM sobre ele;
3. planejar de novo em torno do ponto de projeto, rodar e reajustar;
4. repetir até o índice de confiabilidade (β) parar de mudar.

O planejamento é feito no **espaço normal padrão** e convertido para as variáveis físicas pela transformação de
Nataf. Assim nenhum ponto sai com coesão negativa ou nível d'água acima do terreno, e a correlação é
respeitada. Com variáveis normais e independentes, isso é o mesmo que planejar em μ ± kσ, como no curso.

:class:`EstudoRSM` não roda nada: entrega os pontos e recebe as respostas. Serve para programas que rodam em
fila, horas depois. :func:`superficie_resposta` faz o ciclo inteiro quando a função pode ser chamada direto.

Referências: Bucher, C. G.; Bourgund, U. A fast and efficient response surface approach for structural
reliability problems. *Structural Safety*, 7(1), 57-66, 1990. Myers, R. H.; Montgomery, D. C.;
Anderson-Cook, C. M. *Response Surface Methodology*, 4ª ed., Wiley, 2016.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

import numpy as np

from .form import form
from .planejamento import planejar
from .problema import Problema, ResultadoMetodo

BASES = ("quadratica", "sem_produtos", "linear")


class Superficie:
    """Polinômio ajustado por mínimos quadrados a pontos ``X`` (n, d) com respostas ``y``.

    Atributos principais: ``coef``, ``termos`` (tuplas de índices; ``()`` é a constante), ``r2``, ``r2_ajustado``,
    ``residuos``, ``residuos_loo`` (erro em cada ponto quando ele fica fora do ajuste) e ``rmse_loo``.
    """

    def __init__(self, X, y, nomes=None, base: str = "quadratica", centro=None, escala=None):
        X, y = np.atleast_2d(np.asarray(X, float)), np.asarray(y, float)
        if base not in BASES:
            raise ValueError(f"Base desconhecida: {base!r}. Use uma de {BASES}.")
        if len(X) != len(y):
            raise ValueError("X e y precisam ter o mesmo número de pontos.")
        if not (np.isfinite(X).all() and np.isfinite(y).all()):
            raise ValueError("Há pontos sem resposta. Retire-os antes do ajuste.")
        d = X.shape[1]
        if not len(X):
            raise ValueError("Nenhum ponto tem resposta.")
        self.nomes = list(nomes) if nomes is not None else [f"x{i + 1}" for i in range(d)]
        self.base, self.X, self.y = base, X, y
        self.centro = X.mean(axis=0) if centro is None else np.asarray(centro, float)
        s = X.std(axis=0) if escala is None else np.asarray(escala, float)
        if np.any(s <= 0):
            raise ValueError("Há variável que não muda em nenhum ponto do planejamento.")
        self.escala = s
        self.termos = [()] + [(i,) for i in range(d)]
        if base != "linear":
            self.termos += [(i, i) for i in range(d)]
        if base == "quadratica":
            self.termos += [(i, j) for i in range(d) for j in range(i + 1, d)]
        A = self._matriz(X)
        n, p = A.shape
        if n < p or np.linalg.matrix_rank(A) < p:
            raise ValueError(f"O polinômio tem {p} coeficientes e os {n} pontos válidos não bastam para determiná-los.")
        self.coef = np.linalg.lstsq(A, y, rcond=None)[0]
        self.residuos = y - A @ self.coef
        sqr, sqt = float(self.residuos @ self.residuos), float(((y - y.mean()) ** 2).sum())
        self.r2 = 1 - sqr / sqt if sqt > 0 else 1.0
        self.r2_ajustado = 1 - (sqr / (n - p)) / (sqt / (n - 1)) if n > p and sqt > 0 else None
        Q = np.linalg.qr(A)[0]
        h = (Q ** 2).sum(axis=1)
        solto = h < 1 - 1e-9  # ponto com h = 1 define sozinho um coeficiente e não tem erro de validação
        self.residuos_loo = np.where(solto, self.residuos / np.where(solto, 1 - h, 1), np.nan)
        self.rmse_loo = float(np.sqrt(np.nanmean(self.residuos_loo ** 2))) if solto.any() else None

    def _matriz(self, X):
        Z = (X - self.centro) / self.escala
        return np.column_stack([np.prod(Z[:, list(t)], axis=1) if t else np.ones(len(Z)) for t in self.termos])

    def __call__(self, X) -> np.ndarray:
        return self._matriz(np.atleast_2d(np.asarray(X, float))) @ self.coef

    def funcao(self):
        """A superfície como função de argumentos nomeados, para usar em :class:`Problema`."""
        def g(**v):
            cols = np.broadcast_arrays(*[np.atleast_1d(np.asarray(v[n], float)) for n in self.nomes])
            r = self(np.column_stack(cols))
            return r if any(np.ndim(v[n]) for n in self.nomes) else float(r[0])
        return g

    def rotulo(self, termo) -> str:
        """Nome do termo: ``constante``, ``c``, ``c²`` ou ``c·phi``."""
        if not termo:
            return "constante"
        if len(termo) == 2 and termo[0] == termo[1]:
            return self.nomes[termo[0]] + "²"
        return "·".join(self.nomes[i] for i in termo)


@dataclass
class Rodada:
    """Uma rodada do estudo: planejamento, respostas, ajuste e FORM sobre a superfície."""
    centro_u: np.ndarray
    passo: float
    U: np.ndarray
    X: np.ndarray
    y: np.ndarray | None = None
    superficie: Superficie | None = None
    form: ResultadoMetodo | None = None
    avisos: list = field(default_factory=list)

    @property
    def validos(self):
        return np.isfinite(self.y)


class EstudoRSM:
    """Superfície de resposta em rodadas, para programas que rodam em fila.

    Uso::

        est = EstudoRSM(variaveis, correlacao, limite=1)
        X = est.pontos()          # tabela a rodar no Slide ou no PLAXIS
        est.registrar(fs)         # respostas na mesma ordem (nan = não convergiu)
        while not est.convergiu:  # nova rodada, centrada no ponto de projeto
            est.registrar(rodar(est.pontos()))

    Parâmetros
    ----------
    variaveis, correlacao, limite : ver :class:`Problema`. Use ``limite=1`` para fator de segurança (FS).
    plano : {'composto_central', 'estrela'}
    alfa : distância axial em passos (padrão: rotacional no composto central, 1 na estrela).
    passo, passo_refino : tamanho do passo, em desvios padrão, na primeira rodada e nas seguintes.
    base : base do polinômio (padrão: completa no composto central, sem produtos na estrela).
    tol_beta : mudança em β, entre duas rodadas seguidas, abaixo da qual o estudo para.
    """

    def __init__(self, variaveis: dict, correlacao=None, limite: float = 0.0, plano: str = "composto_central",
                 alfa: float | None = None, passo: float = 1.0, passo_refino: float | None = None,
                 base: str | None = None, tol_beta: float = 0.05):
        self.nomes = list(variaveis)
        self.variaveis, self.correlacao, self.limite = variaveis, correlacao, float(limite)
        self._prob = Problema(lambda **k: 0.0, variaveis, correlacao, limite)
        self.nataf = self._prob.nataf
        self.codigos = planejar(plano, len(self.nomes), alfa)
        self.plano, self.passo = plano, float(passo)
        self.passo_refino = float(passo if passo_refino is None else passo_refino)
        self.base = base or ("quadratica" if plano == "composto_central" else "sem_produtos")
        self.tol_beta = float(tol_beta)
        self.rodadas: list[Rodada] = []

    @property
    def atual(self) -> Rodada | None:
        """Última rodada com respostas."""
        feitas = [r for r in self.rodadas if r.y is not None]
        return feitas[-1] if feitas else None

    @property
    def convergiu(self) -> bool:
        b = self.historico_beta
        return len(b) > 1 and abs(b[-1] - b[-2]) <= self.tol_beta

    @property
    def historico_beta(self) -> list:
        return [float(r.form.beta) for r in self.rodadas if r.form is not None]

    def pontos(self) -> np.ndarray:
        """Pontos (n, d) da rodada em aberto; abre uma nova, no último ponto de projeto, se não houver."""
        if not self.rodadas or self.rodadas[-1].y is not None:
            ant = self.atual
            if ant is None:
                centro, h = np.zeros(len(self.nomes)), self.passo
            else:
                if ant.form is None:
                    raise RuntimeError("A rodada anterior não tem ponto de projeto. Não há onde centrar a próxima.")
                centro, h = np.asarray(ant.form.u_estrela), self.passo_refino
            U = centro + h * self.codigos
            self.rodadas.append(Rodada(centro, h, U, self.nataf.u_para_x(U)))
        return self.rodadas[-1].X

    def abrir(self, U) -> np.ndarray:
        """Reabre uma rodada já planejada (coordenadas ``U`` guardadas em arquivo), sem recalcular o centro."""
        U = np.atleast_2d(np.asarray(U, float))
        if U.shape != self.codigos.shape:
            raise ValueError("A rodada guardada não tem o tamanho deste planejamento.")
        h = self.passo if not self.rodadas else self.passo_refino
        self.rodadas.append(Rodada(U[0].copy(), h, U, self.nataf.u_para_x(U)))
        return self.rodadas[-1].X

    def registrar(self, y) -> Rodada:
        """Recebe as respostas da rodada em aberto, ajusta a superfície e roda o FORM sobre ela."""
        if not self.rodadas or self.rodadas[-1].y is not None:
            raise RuntimeError("Não há rodada em aberto. Chame pontos() antes.")
        r = self.rodadas[-1]
        y = np.asarray(y, float)
        if y.shape != (len(r.X),):
            raise ValueError(f"A rodada tem {len(r.X)} pontos e chegaram {y.size} respostas.")
        r.y = y
        ok = r.validos
        if not ok.all():
            r.avisos.append(f"{int((~ok).sum())} de {len(y)} pontos sem resposta ficaram fora do ajuste.")
        try:
            r.superficie = Superficie(r.X[ok], y[ok], self.nomes, self.base)
        except ValueError:
            r.y = None  # a rodada continua aberta para receber os pontos que faltam
            r.avisos.clear()
            raise
        f = self._form(r)
        if f is None:
            r.avisos.append("O ponto de projeto não foi encontrado sobre a superfície.")
        r.form = f
        return r

    def _form(self, r):
        p = self.problema(r.superficie)
        # a segunda tentativa, com tolerância menor, serve para superfícies curvas, em que o algoritmo converge devagar
        for opcoes in ({}, {"tol_u": 1e-3, "max_iter": 500}):
            candidatos = []
            for u0 in (np.zeros(len(self.nomes)), r.centro_u):
                try:
                    f = form(p, u0=u0, **opcoes)
                except (RuntimeError, FloatingPointError):
                    continue
                if f.convergiu:
                    candidatos.append(f)
            if candidatos:
                break
        return min(candidatos, key=lambda f: abs(f.beta)) if candidatos else None

    def problema(self, superficie: Superficie | None = None) -> Problema:
        """Problema de confiabilidade com a superfície (padrão: a última) no lugar do programa."""
        s = superficie or self.atual.superficie
        return Problema(s.funcao(), self.variaveis, self.correlacao, self.limite, vetorizada=True)

    def dentro(self, U, rodada: Rodada | None = None) -> np.ndarray:
        """Quais pontos de ``U`` ficam na esfera coberta pelo planejamento. Fora dela a superfície extrapola."""
        r = rodada or self.atual
        raio = r.passo * np.linalg.norm(self.codigos, axis=1).max()
        return np.linalg.norm(np.atleast_2d(U) - r.centro_u, axis=1) <= raio * (1 + 1e-9)


def superficie_resposta(problema: Problema, max_rodadas: int = 6, **opcoes) -> ResultadoMetodo:
    """Superfície de resposta iterativa para uma função que pode ser chamada direto.

    ``opcoes`` vão para :class:`EstudoRSM`. O resultado traz β e pf do FORM sobre a última superfície e, em
    ``detalhes``, o ``estudo`` completo, ``x_estrela``, ``alfa``, ``importancia`` e ``historico_beta``.

    >>> from nucleo import Variavel, Problema
    >>> v = {'R': Variavel('normal', 10, desvio=2), 'S': Variavel('normal', 5, desvio=1)}
    >>> r = superficie_resposta(Problema(lambda R, S: R - S, v))
    >>> round(r.beta, 4)  # 5 / raiz de 5
    2.2361
    """
    t0, ev0 = time.perf_counter(), problema.g.n_avaliacoes
    est = EstudoRSM(problema.variaveis, problema.R, problema.limite, **opcoes)
    for _ in range(max_rodadas):
        r = est.registrar(problema.g(est.pontos()) + problema.limite)
        if est.convergiu or r.form is None:
            break
    f = est.atual.form
    if f is None:
        raise RuntimeError("A superfície de resposta não chegou a um ponto de projeto.")
    det = {k: f.detalhes[k] for k in ("x_estrela", "u_estrela", "alfa", "importancia", "gama")}
    det |= {"estudo": est, "historico_beta": est.historico_beta, "rodadas": len(est.rodadas), "convergiu": est.convergiu}
    if not est.convergiu:
        det["aviso"] = f"β ainda mudava depois de {len(est.rodadas)} rodadas."
    return ResultadoMetodo("Superfície de resposta", f.beta, f.pf, time.perf_counter() - t0,
                           problema.g.n_avaliacoes - ev0, det)
