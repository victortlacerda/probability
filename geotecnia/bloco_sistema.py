r"""Bloco de coroamento como sistema de estacas (Fase 7C).

A ruptura de uma estaca não é a ruptura do bloco: a carga passa para as outras, e o bloco só
falha quando as restantes não a suportam. É um sistema em paralelo com redistribuição de carga
(feixe de Daniels, 1945), e não o paralelo clássico, em que os componentes não interagem.

**Carga em cada estaca** (bloco rígido, momentos proporcionais à carga: excentricidades constantes):

.. math::
   F_i = N\,w_i \qquad w_i = \frac{1}{n} + \frac{e_x x_i}{\sum x^2} + \frac{e_y y_i}{\sum y^2}

**Depois da ruptura** a estaca mantém a fração :math:`\psi` da sua resistência: 0 é ruptura frágil,
em que ela perde toda a carga; 1 é ruptura dúctil, em que ela continua com a carga de ruptura.

**Giro do bloco**

* ``travado``: vigas de travamento impedem o giro, e a carga perdida se divide igualmente;
* ``livre``: as estacas restantes têm de equilibrar a carga e os momentos sozinhas, só com
  compressão. Se não houver equilíbrio possível, o bloco falha.

**Capacidade do bloco** :math:`T(\mathbf{R})`: a carga cresce, as estacas rompem uma a uma e
:math:`T` é o maior valor em equilíbrio. Com carga centrada e giro travado:

.. math::
   T = \max_k \left[(n-k+1)\,R_{(k)} + \psi \sum_{j<k} R_{(j)}\right]

**Resistências**: :math:`R_i = \bar R\, M\, V_i`, com viés do método :math:`M` comum às estacas do bloco e
variação do solo :math:`V_i` lognormal, correlacionada pela distância :math:`d_{ij}` (modelo de Markov):

.. math::
   \rho_{ij} = \exp(-2 d_{ij}/\theta_h)

:math:`\theta_h` é a escala de flutuação horizontal. A correlação vale para os logaritmos.

**Probabilidade de falha**: a parte comum a todas as estacas (carga, viés e parcela comum do solo) é
integrada de forma exata; só a diferença entre estacas é simulada (Monte Carlo condicional):

.. math::
   p_f = E\left[\Phi\left(-\frac{m + \ln T(\mathbf{v})}{s}\right)\right]

Referências: Daniels, H. E. *Proc. R. Soc. London A*, 183, 405-435, 1945. Vanmarcke, E. H. *J. Geotech.
Eng. Div. ASCE*, 103(11), 1227-1246, 1977. Zhang, L.; Tang, W. H.; Ng, C. W. W. *J. Geotech. Geoenviron.
Eng.*, 127(12), 1051-1060, 2001.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy import stats

ARRANJOS = ("1", "2", "3", "4", "5", "6")
GIRO = ("travado", "livre")
FRAGIL, DUCTIL = 0.0, 1.0


def arranjo(n: int, e: float) -> np.ndarray:
    """Coordenadas (m) dos blocos usuais, com distância ``e`` entre eixos. O de 6 é 3 × 2; o de 5 tem estaca central."""
    h = e / 2
    if n == 1:
        return np.zeros((1, 2))
    if n == 2:
        return np.array([[-h, 0], [h, 0]])
    if n == 3:
        r = e / math.sqrt(3)
        return np.array([[0, r], [-h, -r / 2], [h, -r / 2]])
    if n in (4, 5):  # no de 5, e é a distância do centro aos cantos
        a = h if n == 4 else e / math.sqrt(2)
        p = [[-a, -a], [a, -a], [-a, a], [a, a]]
        return np.array(p + ([[0, 0]] if n == 5 else []), float)
    if n == 6:
        return np.array([[x, y] for y in (-h, h) for x in (-e, 0, e)], float)
    raise ValueError("Arranjos prontos para 1 a 6 estacas; para outros, informe as coordenadas.")


def fracoes_de_carga(xy, ex: float = 0.0, ey: float = 0.0) -> np.ndarray:
    """Fração da carga em cada estaca, w. Direção sem braço de alavanca fica por conta da viga de travamento."""
    xy = np.asarray(xy, float)
    w = np.full(len(xy), 1 / len(xy))
    for k, e in ((0, ex), (1, ey)):
        s = float(np.sum(xy[:, k] ** 2))
        if s > 1e-12:
            w += e * xy[:, k] / s
    return w


def _estagio(xy, w, b, vivas, giro):
    """Forças das estacas inteiras, F = T p − Q r, com r = força mantida pelas rompidas. ``None`` se não há equilíbrio."""
    S, D = np.flatnonzero(vivas), np.flatnonzero(~vivas)
    if not len(S):
        return None
    if giro == "travado":
        return S, D, w[S] + w[D].sum() / len(S), np.full((len(S), len(D)), 1 / len(S))
    A = np.c_[np.ones(len(xy)), xy].T
    U, sv, Vt = np.linalg.svd(A[:, S], full_matrices=True)
    posto = int(np.sum(sv > 1e-9 * sv[0]))
    nulo = U[:, posto:]
    if posto < 3 and (np.abs(nulo.T @ b).max() > 1e-9 or (len(D) and np.abs(nulo.T @ A[:, D]).max() > 1e-9)):
        return None
    P = Vt[:posto].T / sv[:posto] @ U[:, :posto].T
    return S, D, P @ b, P @ A[:, D]


def capacidade_bloco(R, xy, ex: float = 0.0, ey: float = 0.0, psi: float = FRAGIL, giro: str = "travado") -> np.ndarray:
    """Maior carga total N que o bloco equilibra, para cada linha de resistências ``R`` (amostras, n).

    >>> capacidade_bloco([[1000, 900]], arranjo(2, 1.2)).round(1).tolist()       # frágil: 2 x 900
    [1800.0]
    >>> capacidade_bloco([[1000, 900]], arranjo(2, 1.2), psi=1).round(1).tolist()  # dúctil: soma
    [1900.0]
    """
    if giro not in GIRO:
        raise ValueError(f"O giro deve ser um de {GIRO}.")
    if not 0 <= psi <= 1:
        raise ValueError("A fração mantida pela estaca rompida deve ficar entre 0 e 1.")
    R, xy = np.atleast_2d(np.asarray(R, float)), np.asarray(xy, float)
    xy = xy - xy.mean(axis=0)
    m, n = R.shape
    if n != len(xy):
        raise ValueError("Número de resistências diferente do número de estacas.")
    w, b = fracoes_de_carga(xy, ex, ey), np.array([1.0, ex, ey])
    livre = giro == "livre"
    T, mantida = np.zeros(m), np.zeros((m, n))
    mascara = np.full(m, 2 ** n - 1)
    ativo = np.ones(m, bool)
    for _ in range(n):
        for k in np.unique(mascara[ativo]):
            est = _estagio(xy, w, b, (k >> np.arange(n)) & 1 == 1, giro)
            i = np.flatnonzero(ativo & (mascara == k))
            if est is None:
                ativo[i] = False
                continue
            S, D, p, Q = est
            q = mantida[np.ix_(i, D)] @ Q.T
            r = R[np.ix_(i, S)]
            pos, neg = p > 1e-12, p < -1e-12
            sup = np.full(r.shape, np.inf)
            solta = np.zeros(r.shape, bool)
            sup[:, pos] = (r + q)[:, pos] / p[pos]
            inf = np.zeros(len(i))
            if livre:
                if pos.any():
                    inf = np.maximum(inf, (q[:, pos] / p[pos]).max(axis=1))
                sup[:, neg] = q[:, neg] / p[neg]
                solta[:, neg] = True
                nulo = ~pos & ~neg
                escala = 1e-9 * r.max()
                sup[:, nulo] = np.where((q[:, nulo] > escala) | (-q[:, nulo] > r[:, nulo] + escala), -np.inf, np.inf)
                solta[:, nulo] = q[:, nulo] > escala
            j = sup.argmin(axis=1)
            linha = np.arange(len(i))
            h = sup[linha, j]
            ok = np.isfinite(h) & (h >= inf * (1 - 1e-9))
            T[i[ok]] = np.maximum(T[i[ok]], h[ok])
            sai = S[j]
            mantida[i, sai] = np.where(solta[linha, j], 0.0, psi * R[i, sai])
            mascara[i] = k & ~(1 << sai)
    return T


def correlacao_espacial(xy, theta_h: float) -> np.ndarray:
    r"""Correlação entre estacas pela distância: :math:`\rho = \exp(-2d/\theta_h)`.

    >>> round(float(correlacao_espacial(arranjo(2, 1.2), 50)[0, 1]), 3)
    0.953
    """
    if theta_h <= 0:
        raise ValueError("A escala de flutuação deve ser positiva.")
    xy = np.asarray(xy, float)
    d = np.linalg.norm(xy[:, None] - xy[None], axis=2)
    return np.exp(-2 * d / theta_h)


@dataclass(frozen=True)
class Incertezas:
    """Coeficientes de variação (CV) da carga, do viés do método e da variação do solo entre estacas."""
    cv_carga: float = 0.08
    cv_metodo: float = 0.30
    cv_solo: float = 0.20
    vies: float = 1.0

    def __post_init__(self):
        if min(self.cv_carga, self.cv_metodo, self.cv_solo) < 0 or self.vies <= 0:
            raise ValueError("Os coeficientes de variação não podem ser negativos e o viés deve ser positivo.")

    @property
    def zetas(self):
        """Desvios padrão dos logaritmos: carga, método e solo."""
        return tuple(math.sqrt(math.log1p(v * v)) for v in (self.cv_carga, self.cv_metodo, self.cv_solo))


@dataclass
class ResultadoBloco:
    """Probabilidades de falha (pf) do bloco e das estacas."""
    pf: float             # bloco
    pf_primeira: float    # pelo menos uma estaca rompe
    pf_estaca: float      # estaca mais carregada, isolada
    cv_pf: float          # precisão da simulação
    rho: np.ndarray       # correlação das resistências (logaritmos), já com o viés comum
    w: np.ndarray

    @property
    def beta(self):
        """Índice de confiabilidade (β) do bloco."""
        return float(-stats.norm.ppf(self.pf))

    @property
    def beta_estaca(self):
        return float(-stats.norm.ppf(self.pf_estaca))


def _fatorar(corr):
    """Separa a maior parcela comum t: corr = t 1 1ᵀ + L Lᵀ."""
    n = len(corr)
    if n == 1 or corr.min() >= 1 - 1e-9:
        return 1.0, np.zeros((n, n))
    um = np.ones(n)
    t = 1 / float(um @ np.linalg.solve(corr, um))
    val, vec = np.linalg.eigh(corr - t)
    if val.min() < -1e-8:
        raise ValueError("A matriz de correlação não é válida (não é positiva definida).")
    return t, vec * np.sqrt(val.clip(0))


def pf_bloco(N: float, R: float, xy, inc: Incertezas = Incertezas(), theta_h: float | None = 50.0,
             rho: float | None = None, ex: float = 0.0, ey: float = 0.0, psi: float = FRAGIL,
             giro: str = "travado", n: int = 40_000, semente: int = 1) -> ResultadoBloco:
    """Probabilidade de falha do bloco.

    Parâmetros
    ----------
    N : float
        Carga média do pilar (kN).
    R : float
        Resistência média prevista de cada estaca (kN), sem o viés.
    theta_h : float
        Escala de flutuação horizontal (m), usada quando ``rho`` não é informado. O viés do método é comum.
    rho : float, opcional
        Correlação fixa entre as resistências totais, incluindo o viés: 0 repete a hipótese de estacas
        independentes dos artigos de referência e 1 é a correlação total.
    ex, ey : float
        Excentricidades M/N (m).
    """
    xy = np.asarray(xy, float)
    zS, zM, zV = inc.zetas
    k = len(xy)
    if rho is None:
        corr = correlacao_espacial(xy, theta_h)
        total = zM ** 2 + zV ** 2
        rho_total = (zM ** 2 + zV ** 2 * corr) / total if total else np.ones((k, k))
    else:
        if not 0 <= rho <= 1:
            raise ValueError("A correlação deve ficar entre 0 e 1.")
        corr = np.full((k, k), float(rho)) + (1 - rho) * np.eye(k)
        zV, zM, rho_total = math.hypot(zM, zV), 0.0, corr
    t, L = _fatorar(corr)
    s = math.sqrt(zS ** 2 + zM ** 2 + t * zV ** 2)
    if s == 0:
        raise ValueError("Sem nenhuma incerteza a probabilidade de falha não está definida.")
    m = math.log(inc.vies * R / N) + (zS ** 2 - zM ** 2 - zV ** 2) / 2
    w = fracoes_de_carga(xy - xy.mean(axis=0), ex, ey)
    if L.any():
        metade = np.random.default_rng(semente).standard_normal((n // 2, k))
        V = np.exp(zV * np.r_[metade, -metade] @ L.T)
    else:
        V = np.ones((1, k))
    with np.errstate(divide="ignore"):
        T = capacidade_bloco(V, xy, ex, ey, psi, giro)
        p = stats.norm.cdf(-(m + np.log(T)) / s)
        Tp = np.where(w > 0, V / np.where(w > 0, w, 1), np.inf).min(axis=1)
        p1 = stats.norm.cdf(-(m + np.log(Tp)) / s)
    pf = float(p.mean())
    pares = (p[:len(p) // 2] + p[len(p) // 2:]) / 2 if len(p) > 1 else p
    cv = float(pares.std() / math.sqrt(len(pares)) / pf) if pf > 0 and len(p) > 1 else 0.0
    b1 = (m - math.log(w.max())) / math.sqrt(zS ** 2 + zM ** 2 + zV ** 2)
    return ResultadoBloco(pf, float(p1.mean()), float(stats.norm.sf(b1)), cv, rho_total, w)


def daniels(x, n: int, cdf):
    r"""Probabilidade de um feixe de ``n`` elementos independentes e frágeis não suportar a carga total ``x``.

    .. math::
       G_n(x) = \sum_{k=1}^{n} (-1)^{k+1} \binom{n}{k} F(x/n)^k\, G_{n-k}(x), \qquad G_0 = 1

    Solução exata do sistema em paralelo com redistribuição; confere a simulação.
    """
    G = [np.ones_like(np.asarray(x, float))]
    for i in range(1, n + 1):
        F = cdf(np.asarray(x, float) / i)
        G.append(sum((-1) ** (k + 1) * math.comb(i, k) * F ** k * G[i - k] for k in range(1, i + 1)))
    return G[n]
